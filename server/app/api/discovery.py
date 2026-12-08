from collections import Counter
from datetime import timedelta

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.catalog import CHARTERS, SLOT_LABELS, STYLE_LABELS
from app.db import (
    DB,
    InteractionRow,
    SessionKey,
    audit,
    card_for,
    memories_for,
    save_card,
    save_look,
)
from app.editorial import breakdowns, build_card, deck, series_looks
from app.engine.explain import generate
from app.engine.memory import (
    active_memories,
    current_time,
    explore_styles,
    style_accent,
)
from app.engine.parse import DEMO_WEATHER, brief_for
from app.errors import AppError
from app.models import (
    Breakdown,
    Explore,
    GenerateRequest,
    GenerateSource,
    HotLook,
    MuseDeckCard,
    MuseRequest,
    Series,
    StyleCard,
    Today,
)

router = APIRouter(tags=["discovery"])
DEMO_HOT_COUNTS = {
    "look_editorial_urban_minimal_1": (180, 40, 18),
    "look_deck_02": (152, 34, 15),
    "look_editorial_avant_romantic_1": (126, 27, 12),
    "look_deck_04": (101, 22, 9),
    "look_editorial_urban_minimal_2": (78, 16, 6),
    "look_deck_06": (56, 11, 4),
    "look_editorial_avant_romantic_2": (36, 6, 2),
    "look_deck_09": (20, 3, 1),
}


@router.get("/muse/deck")
def get_deck() -> list[MuseDeckCard]:
    return list(deck().values())


@router.post("/muse/card")
def muse_card(payload: MuseRequest, db: DB, session_id: SessionKey) -> StyleCard:
    card = build_card(payload)
    save_card(db, session_id, card)
    db.commit()
    return card


@router.get("/today")
def today(
    db: DB,
    session_id: SessionKey,
    city: str = Query("Beijing", min_length=1, max_length=80),
    seed: int = 0,
) -> Today:
    now = current_time()
    card = card_for(db, session_id)
    brief = brief_for(
        GenerateRequest(
            source=GenerateSource(type="today", scene="commute"),
            weather=DEMO_WEATHER.model_copy(update={"city": city}),
            seed=seed,
        ),
        active_memories(memories_for(db, session_id), now),
        card,
    )
    look = generate(brief, count=1)[0]
    outer = next(entry.item for entry in look.items if entry.slot == "outer")
    core = next(entry for entry in look.items if entry.role == "core")
    reasons = [
        f"晴 2°C 时，先用「{outer.name}」挡住通勤路上的冷风，进室内再脱外层。",
        f"「{core.item.name}」定下{SLOT_LABELS[core.slot]}的轮廓。{look.material_relations[0].text}",
    ]
    if card:
        reasons.append(f"按你的「{card.name}」名片取{look.target_style.label}的线条。")
    avoid = [
        memory.constraint.value
        for memory in brief.memories
        if memory.constraint.kind.startswith("avoid_")
    ]
    if avoid:
        reasons.append(f"已避开偏好里列出的{'、'.join(dict.fromkeys(avoid))}。")
    meeting = any(memory.scope == "today" and "见客户" in memory.text for memory in brief.memories)
    items = tuple(entry.item for entry in look.items)
    for style in explore_styles(brief.memories):
        label = STYLE_LABELS[style]
        if accent := style_accent(items, style):
            reasons.append(f"{label}元素放在「{accent.name}」上。")
        elif meeting:
            reasons.append(f"今天先满足见客户的穿着要求，{label}留到周末。")
        else:
            reasons.append(f"今天先按场合和天气搭配，{label}留到周末。")
    save_look(db, session_id, look)
    audit(db, session_id, look.id, "today", now)
    db.commit()
    return Today(
        weather=brief.context.weather,
        scene_hint="commute",
        look=look,
        reasons=reasons,
        memories_applied=list(brief.memories),
    )


@router.get("/explore")
def explore(db: DB) -> Explore:
    now = current_time()
    week = now.isocalendar()
    selected = series_looks()
    known = {look.id: look for looks in selected.values() for look in looks}
    known.update({card.look.id: card.look for card in deck().values()})
    events = db.scalars(
        select(InteractionRow)
        .where(
            InteractionRow.look_id.in_(known),
            InteractionRow.created_at >= (now - timedelta(hours=72)).isoformat(),
        )
        .order_by(InteractionRow.id)
    )
    favorite = set()
    remixes = Counter()
    critiques = set()
    for action in events:
        pair = (action.session_id, action.look_id)
        if action.type == "favorite":
            favorite.add(pair)
        elif action.type == "unfavorite":
            favorite.discard(pair)
        elif action.type in {"swap", "modify"}:
            remixes[action.look_id] += 1
        if action.structured:
            critiques.add(pair)
    saves = Counter(look_id for _, look_id in favorite)
    grounded = Counter(look_id for _, look_id in critiques)
    for look_id, (base_saves, base_remixes, base_critiques) in DEMO_HOT_COUNTS.items():
        saves[look_id] += base_saves
        remixes[look_id] += base_remixes
        grounded[look_id] += base_critiques
    ranked = sorted(
        known, key=lambda key: saves[key] * 2 + remixes[key] + grounded[key] * 3, reverse=True
    )
    return Explore(
        series=[
            Series(
                key=key,
                label=CHARTERS[key].label,
                charter_version=CHARTERS[key].version,
                week=f"{week.year}-W{week.week:02}",
                looks=looks,
            )
            for key, looks in selected.items()
        ],
        hot_72h=[
            HotLook(
                look=known[key],
                rank=rank,
                saves=saves[key],
                remixes=remixes[key],
                grounded_critiques=grounded[key],
            )
            for rank, key in enumerate(ranked[:8], 1)
        ],
        breakdowns=list(breakdowns().values()),
    )


@router.get("/explore/breakdowns/{breakdown_id}")
def breakdown(breakdown_id: str) -> Breakdown:
    detail = breakdowns().get(breakdown_id)
    if detail is None:
        raise AppError(404, "not_found", "没有找到这篇风格拆解。")
    return detail
