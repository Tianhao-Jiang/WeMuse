import asyncio
import json
import os
from collections.abc import AsyncIterator
from contextlib import suppress
from time import perf_counter
from uuid import uuid4

from fastapi import APIRouter, Response
from starlette.concurrency import run_in_threadpool
from starlette.responses import StreamingResponse

from app.api.catalog import VERSION
from app.catalog import BY_SLOT, ITEMS, SLOT_LABELS
from app.db import (
    DB,
    LookRow,
    SessionKey,
    audit,
    card_for,
    memories_for,
    save_look,
    save_memory,
    serialize_edits,
)
from app.editorial import public_look
from app.engine.check import checks
from app.engine.explain import generate, make_look, replace_item
from app.engine.llm import choose_titles
from app.engine.memory import active_memories, current_time
from app.engine.nl import edit_look, look_brief, parse_instruction
from app.engine.parse import Brief, brief_for
from app.engine.rank import item_merit
from app.engine.swap import swap_reason
from app.errors import AppError
from app.models import (
    Alternative,
    Generated,
    GenerateRequest,
    GenerationModel,
    LockRequest,
    Look,
    Modified,
    ModifyRequest,
    Slot,
    SwapRequest,
)

router = APIRouter(prefix="/looks", tags=["looks"])


def find_look(db: DB, session_id: str, look_id: str) -> tuple[Look, frozenset[str]]:
    row = db.get(LookRow, (session_id, look_id))
    if row:
        return Look.model_validate(row.payload), frozenset(row.rejected)
    look = public_look(look_id)
    if look:
        return look, frozenset()
    raise AppError(404, "not_found", "没有找到这套搭配。")


def request_brief(payload: GenerateRequest, db: DB, session_id: str) -> Brief:
    return brief_for(
        payload,
        active_memories(memories_for(db, session_id), current_time()),
        card_for(db, session_id),
    )


def save_batch(db: DB, session_id: str, looks: list[Look], brief: Brief, task_id: str) -> None:
    for look in looks:
        save_look(db, session_id, look, brief.rejected)
    audit(db, session_id, task_id, "generate", current_time())
    db.commit()


@router.post("/generate")
async def generate_looks(payload: GenerateRequest, db: DB, session_id: SessionKey) -> Generated:
    started = perf_counter()
    brief = await run_in_threadpool(request_brief, payload, db, session_id)
    looks = await run_in_threadpool(generate, brief)
    llm = await choose_titles(looks)
    task_id = str(uuid4())
    await run_in_threadpool(save_batch, db, session_id, looks, brief, task_id)
    return Generated(
        task_id=task_id,
        formulas=[look.formula for look in looks],
        looks=looks,
        model=GenerationModel(
            engine="llm" if llm else "rules",
            version=VERSION,
            elapsed_ms=round((perf_counter() - started) * 1000),
        ),
    )


def event(name: str, payload: dict) -> str:
    return (
        f"event: {name}\ndata: {json.dumps(payload, ensure_ascii=False, separators=(',', ':'))}\n\n"
    )


@router.post("/generate/stream", response_class=StreamingResponse)
async def generate_stream(
    payload: GenerateRequest,
    response: Response,
    db: DB,
    session_id: SessionKey,
) -> StreamingResponse:
    started = perf_counter()
    brief = await run_in_threadpool(request_brief, payload, db, session_id)
    looks = await run_in_threadpool(generate, brief)
    task_id = str(uuid4())
    delay = max(0, int(os.environ.get("WEMUSE_STREAM_DELAY_MS", "350"))) / 1000
    await run_in_threadpool(save_batch, db, session_id, looks, brief, task_id)

    async def stream() -> AsyncIterator[str]:
        variants = [look.model_copy() for look in looks]
        title_task = asyncio.create_task(choose_titles(variants))
        try:
            yield event("parsed", brief.stream_data())
            for look in looks:
                await asyncio.sleep(delay)
                yield event("formula", {"tier": look.tier, "formula": look.formula})
            await asyncio.sleep(delay)
            if title_task.done() and title_task.result():
                await run_in_threadpool(save_titles, db, session_id, variants)
                selected = variants
            else:
                title_task.cancel()
                selected = looks
            for index, look in enumerate(selected):
                if index:
                    await asyncio.sleep(delay)
                yield event("look", look.model_dump(mode="json"))
            await asyncio.sleep(delay)
            yield event(
                "done", {"task_id": task_id, "elapsed_ms": round((perf_counter() - started) * 1000)}
            )
        finally:
            if not title_task.done():
                title_task.cancel()
                with suppress(asyncio.CancelledError):
                    await title_task

    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    if cookie := response.headers.get("set-cookie"):
        headers["Set-Cookie"] = cookie
    return StreamingResponse(stream(), media_type="text/event-stream", headers=headers)


def save_titles(db: DB, session_id: str, looks: list[Look]) -> None:
    serialize_edits(db, session_id)
    for look in looks:
        row = db.get(LookRow, (session_id, look.id))
        if row:
            row.payload = {**row.payload, "title": look.title}
    db.commit()


@router.get("/{look_id}")
def get_look(look_id: str, db: DB, session_id: SessionKey) -> Look:
    return find_look(db, session_id, look_id)[0]


@router.get("/{look_id}/alternatives")
def alternatives(look_id: str, slot: Slot, db: DB, session_id: SessionKey) -> list[Alternative]:
    look, rejected = find_look(db, session_id, look_id)
    current = next((entry for entry in look.items if entry.slot == slot), None)
    if current is None:
        raise AppError(409, "slot_unavailable", f"这套搭配没有独立的{SLOT_LABELS[slot]}位置。")
    brief = look_brief(
        look, active_memories(memories_for(db, session_id), current_time()), rejected
    )
    original = tuple(entry.item for entry in look.items)
    style = look.target_style.key
    ranked = []
    status_order = {"compatible": 2, "conditional_tension": 1, "hard_conflict": 0}
    for item in BY_SLOT[slot]:
        if item.id == current.item.id:
            continue
        report = checks(replace_item(original, slot, item), brief, style)
        ranked.append(
            (
                status_order[report.status],
                item_merit(item, style, look.tier, brief),
                Alternative(
                    item=item,
                    predicted=report.status,
                    reason=swap_reason(current.item, item, report, look.context.scene),
                ),
            )
        )
    ranked.sort(key=lambda option: option[:2], reverse=True)
    return [option[2] for option in ranked[:8]]


@router.post("/{look_id}/swap")
def swap(look_id: str, payload: SwapRequest, db: DB, session_id: SessionKey) -> Look:
    serialize_edits(db, session_id)
    look, rejected = find_look(db, session_id, look_id)
    current = next((entry for entry in look.items if entry.slot == payload.slot), None)
    if current is None:
        raise AppError(
            409, "slot_unavailable", f"这套搭配没有独立的{SLOT_LABELS[payload.slot]}位置。"
        )
    if current.locked:
        raise AppError(409, "locked_conflict", f"请先解锁「{current.item.name}」。")
    replacement = ITEMS.get(payload.item_id)
    if replacement is None:
        raise AppError(404, "not_found", "目录中没有这件单品。")
    if replacement.category != payload.slot or replacement.id == current.item.id:
        raise AppError(400, "invalid_swap", "请选择同位置的另一件单品。")
    brief = look_brief(
        look, active_memories(memories_for(db, session_id), current_time()), rejected
    )
    items = replace_item(tuple(entry.item for entry in look.items), payload.slot, replacement)
    report = checks(items, brief, look.target_style.key)
    if report.status == "hard_conflict":
        reason = next(note.text for note in report.notes if note.status == "hard_conflict")
        raise AppError(409, "hard_conflict", reason)
    core = replacement.id if current.item.id == look.core_item_id else look.core_item_id
    updated = make_look(items, core, brief, look.target_style.key, look.tier, parent=look)
    save_look(db, session_id, updated, rejected)
    audit(db, session_id, look.id, "swap", current_time())
    db.commit()
    return updated


@router.post("/{look_id}/lock")
def lock(look_id: str, payload: LockRequest, db: DB, session_id: SessionKey) -> Look:
    serialize_edits(db, session_id)
    look, rejected = find_look(db, session_id, look_id)
    if not any(entry.item.id == payload.item_id for entry in look.items):
        raise AppError(404, "not_found", "这套搭配里没有要锁定的单品。")
    entries = [
        entry.model_copy(update={"locked": payload.locked})
        if entry.item.id == payload.item_id
        else entry
        for entry in look.items
    ]
    locked_look = look.model_copy(update={"items": entries})
    brief = look_brief(
        locked_look,
        active_memories(memories_for(db, session_id), current_time()),
        rejected,
    )
    refreshed = make_look(
        tuple(entry.item for entry in entries),
        look.core_item_id,
        brief,
        look.target_style.key,
        look.tier,
        look_id=look.id,
    )
    updated = locked_look.model_copy(
        update={
            "swap_suggestion": refreshed.swap_suggestion,
            "check": refreshed.check,
        }
    )
    save_look(db, session_id, updated, rejected)
    db.commit()
    return updated


@router.post("/{look_id}/modify")
def modify(look_id: str, payload: ModifyRequest, db: DB, session_id: SessionKey) -> Modified:
    serialize_edits(db, session_id)
    look, rejected = find_look(db, session_id, look_id)
    now = current_time()
    interpretation = parse_instruction(payload.instruction, look, now)
    brief = look_brief(look, active_memories(memories_for(db, session_id), now), rejected)
    result = edit_look(look, interpretation, brief)
    if memory := interpretation.memory:
        save_memory(db, session_id, memory)
    save_look(db, session_id, result.look, rejected)
    if result.diff:
        audit(db, session_id, look.id, "modify", now)
    db.commit()
    return result
