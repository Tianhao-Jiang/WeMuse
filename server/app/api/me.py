import re
from datetime import datetime, timedelta

from fastapi import APIRouter, Response
from sqlalchemy import select

from app.api.looks import find_look
from app.db import (
    DB,
    InteractionRow,
    MemoryRow,
    SessionKey,
    SessionRow,
    audit,
    card_for,
    memories_for,
    save_card,
    save_memory,
    serialize_edits,
)
from app.engine.memory import current_time, expiration, make_memory, read_memory
from app.errors import AppError
from app.models import (
    InteractionRequest,
    InteractionResult,
    Look,
    Memory,
    MemoryPatch,
    MemoryRequest,
    Progress,
    ProgressThresholds,
    SavedType,
    StyleCard,
)

router = APIRouter(tags=["me"])
SAVED_STATES: tuple[SavedType, ...] = ("favorite", "plan", "worn")
CRITIQUE = re.compile(r"(?:材质|面料|天气|颜色|配色|风格|场景|场合|版型)\s*[：:]\s*[^，。；\n]{4,}")


def saved_states(rows: list[InteractionRow]) -> dict[str, dict[SavedType, int]]:
    by_look: dict[str, dict[SavedType, int]] = {}
    for row in rows:
        if row.look_id is None:
            continue
        state = by_look.setdefault(row.look_id, {})
        if row.type == "unfavorite":
            state.pop("favorite", None)
        elif row.type in SAVED_STATES:
            state[row.type] = row.id
    return by_look


@router.post("/interactions")
def add_interaction(
    payload: InteractionRequest, db: DB, session_id: SessionKey
) -> InteractionResult:
    find_look(db, session_id, payload.look_id)
    structured = bool(
        payload.type in {"reject", "worn"} and payload.note and CRITIQUE.search(payload.note)
    )
    audit(db, session_id, payload.look_id, payload.type, current_time(), structured=structured)
    db.flush()
    events = list(
        db.scalars(
            select(InteractionRow)
            .where(
                InteractionRow.session_id == session_id,
                InteractionRow.look_id == payload.look_id,
            )
            .order_by(InteractionRow.id)
        )
    )
    states = saved_states(events).get(payload.look_id, {})
    db.commit()
    return InteractionResult(saved_state=[state for state in SAVED_STATES if state in states])


@router.get("/me/looks")
def my_looks(state: SavedType, db: DB, session_id: SessionKey) -> list[Look]:
    events = list(
        db.scalars(
            select(InteractionRow)
            .where(
                InteractionRow.session_id == session_id,
                InteractionRow.type.in_((state, "unfavorite") if state == "favorite" else (state,)),
            )
            .order_by(InteractionRow.id)
        )
    )
    saved = [
        (states[state], look_id)
        for look_id, states in saved_states(events).items()
        if state in states
    ]
    return [find_look(db, session_id, look_id)[0] for _, look_id in sorted(saved, reverse=True)]


@router.get("/me/style-card")
def get_card(db: DB, session_id: SessionKey) -> StyleCard | None:
    return card_for(db, session_id)


@router.put("/me/style-card")
def put_card(payload: StyleCard, db: DB, session_id: SessionKey) -> StyleCard:
    save_card(db, session_id, payload)
    db.commit()
    return payload


@router.get("/me/memories")
def list_memories(db: DB, session_id: SessionKey) -> list[Memory]:
    now = current_time()
    return [
        memory.model_copy(update={"active": False})
        if memory.expires_at and datetime.fromisoformat(memory.expires_at) <= now
        else memory
        for memory in memories_for(db, session_id)
    ]


@router.post("/me/memories")
def add_memory(payload: MemoryRequest, db: DB, session_id: SessionKey) -> Memory:
    memory = make_memory(payload.text, current_time())
    save_memory(db, session_id, memory)
    db.commit()
    return memory


def find_memory(db: DB, session_id: str, memory_id: str) -> MemoryRow:
    row = db.get(MemoryRow, (session_id, memory_id))
    if row is None:
        raise AppError(404, "not_found", "没有找到这条偏好记忆。")
    return row


@router.patch("/me/memories/{memory_id}")
def patch_memory(memory_id: str, payload: MemoryPatch, db: DB, session_id: SessionKey) -> Memory:
    serialize_edits(db, session_id)
    row = find_memory(db, session_id, memory_id)
    memory = read_memory(row.payload)
    now = current_time()
    changes = payload.model_dump(exclude_none=True)
    if payload.scope is not None:
        changes["expires_at"] = expiration(payload.scope, now)
    elif payload.active is True and memory.scope == "today":
        changes["expires_at"] = expiration("today", now)
    updated = memory.model_copy(update=changes)
    row.payload = updated.model_dump(mode="json")
    db.commit()
    return updated


@router.delete("/me/memories/{memory_id}", status_code=204)
def delete_memory(memory_id: str, db: DB, session_id: SessionKey) -> Response:
    serialize_edits(db, session_id)
    db.delete(find_memory(db, session_id, memory_id))
    db.commit()
    return Response(status_code=204)


@router.get("/me/progress")
def progress(db: DB, session_id: SessionKey) -> Progress:
    session = db.get(SessionRow, session_id)
    now = current_time()
    today = now.date()
    events = list(db.scalars(select(InteractionRow).where(InteractionRow.session_id == session_id)))
    active_days = {
        datetime.fromisoformat(event.created_at).date()
        for event in events
        if event.type != "unfavorite"
        and today - timedelta(days=27) <= datetime.fromisoformat(event.created_at).date() <= today
    }
    weeks = {(day.isocalendar().year, day.isocalendar().week) for day in active_days}
    values = {
        "account_age_days": max(
            0, (today - datetime.fromisoformat(session.created_at).date()).days
        ),
        "active_days_28": len(active_days),
        "weeks_spanned": len(weeks),
        "private_tasks": sum(event.type in {"generate", "modify", "demo_task"} for event in events),
        "structured_critiques": len({event.look_id for event in events if event.structured}),
    }
    thresholds = ProgressThresholds()
    labels = {
        "account_age_days": "使用满 {n} 天。",
        "active_days_28": "在最近 28 天完成 {n} 个有效活跃日。",
        "weeks_spanned": "活跃记录跨至少 {n} 个自然周。",
        "private_tasks": "完成 {n} 次私人搭配任务。",
        "structured_critiques": "完成 {n} 次有具体观察的试评。",
    }
    next_steps = [
        labels[key].format(n=target)
        for key, target in thresholds.model_dump().items()
        if values[key] < target
    ]
    if not session.safety_clear:
        next_steps.append("待社区安全状态确认后开放资格。")
    return Progress(
        **values,
        safety_clear=session.safety_clear,
        thresholds=thresholds,
        unlocked=not next_steps,
        next_steps=next_steps,
    )
