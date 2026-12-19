import re
from dataclasses import replace
from datetime import datetime

from app.catalog import BY_SLOT, SCENE_LABELS, SHAPES, SLOT_LABELS
from app.engine.check import checks
from app.engine.explain import make_look, replace_item
from app.engine.filter import (
    constraint_notes,
    hard_reasons,
    suits_scene,
    warmth_adjustment,
)
from app.engine.memory import (
    COLORS,
    MATERIALS,
    NEGATIVE,
    SHAPE_ALIASES,
    color_matches,
    make_memory,
    material_matches,
    mention,
    shape_matches,
)
from app.engine.parse import Brief
from app.engine.rank import item_merit
from app.errors import AppError
from app.models import (
    Change,
    Diff,
    Interpretation,
    Item,
    Look,
    Memory,
    Modified,
    Slot,
)

SLOT_ALIASES: dict[Slot, tuple[str, ...]] = {
    "outer": ("外套", "夹克", "风衣", "大衣", "西装", "西服", "开衫", "羽绒服"),
    "top": ("上装", "上衣", "内搭", "衬衫", "T恤", "针织衫", "毛衣", "卫衣", "吊带"),
    "bottom": ("下装", "裤子", "裤", "半裙", "半身裙", "裙子", "短裙", "裙"),
    "onepiece": ("连衣裙", "针织裙", "衬衫裙", "吊带裙"),
    "shoes": ("鞋子", "鞋", "长靴", "短靴", "靴子", "靴", "玛丽珍"),
}
SCENE_ALIASES = {key: (label,) for key, label in SCENE_LABELS.items()} | {
    "commute": ("通勤", "上班", "办公室", "日常办公"),
    "date": ("约会", "约见", "见家长", "相亲"),
    "concert": ("演唱会", "音乐节", "看演出"),
    "interview": ("面试", "求职"),
    "weekend": ("周末", "休闲", "散步", "逛街", "看展", "逛展"),
    "travel": ("旅行", "旅游", "出差", "坐飞机"),
    "party": (
        "派对",
        "聚会",
        "晚宴",
        "宴会",
        "婚礼",
        "婚宴",
        "喜宴",
        "年会",
        "酒会",
        "晚会",
        "生日会",
    ),
    "campus": ("校园", "上课", "上学", "开学"),
}
KEEP = re.compile(r"保留|留着|留住|不动|不要动|别动|别换|不换")
SWAP = re.compile(r"换成|换一[双件条款套]|换个|换件|换双|换条|换下|换掉|换|改成|改|选")
MODIFIERS: tuple[tuple[str, str], ...] = (
    (r"暖和|保暖|暖一点|更暖|加厚|厚一点|怕冷", "warmth:+1"),
    (r"凉快|薄一点|更薄|透气|清凉", "warmth:-1"),
    (r"更正式|正式一点|正式些|正式点|商务一些|商务一点", "formality:+1"),
    (r"随意|休闲一点|放松一点|轻松一点", "formality:-1"),
    (r"亮一点|亮一些|更亮|有光泽|亮面|闪一点", "sheen:up"),
    (r"低调一点|低调些|低调点|哑光|少一点光泽|不要太亮", "sheen:down"),
    (r"宽松|松一点|松些|松弛", "silhouette:relaxed"),
    (r"修身一点|合身一点", "silhouette:fitted"),
)
SHEEN = {"matte": 0, "soft": 1, "high": 2}


def unparsed() -> AppError:
    return AppError(
        400,
        "unparsed",
        "没太听懂。可以试试「保留外套，换成适合通勤的鞋」「外套暖和一点」「今天不想穿黑色」。",
    )


def named_slots(text: str) -> list[Slot]:
    words = [
        (match.start(), -len(word), slot)
        for slot, variants in SLOT_ALIASES.items()
        for word in variants
        for match in re.finditer(re.escape(word), text)
    ]
    result = []
    until = -1
    for start, negative_length, slot in sorted(words):
        if start >= until:
            until = start - negative_length
            if slot not in result:
                result.append(slot)
    return result


def segment(text: str) -> list[str]:
    return list(
        filter(
            None,
            re.split(r"[，,。；;！!？?、]|然后|同时|(?:并且?|再)(?=换|改|保留)", text),
        )
    )


def parse_instruction(text: str, look: Look, now: datetime) -> Interpretation:
    by_slot = {entry.slot: entry for entry in look.items}
    keep: list[Slot] = []
    changes: dict[Slot, list[str]] = {}
    memory = None

    def in_look(slot: Slot) -> Slot:
        if slot in {"top", "bottom"} and "onepiece" in by_slot:
            return "onepiece"
        return slot

    for part in segment(text):
        keep_match = KEEP.search(part)
        swap_match = SWAP.search(part)
        if keep_match:
            kept = (
                part[: swap_match.start()]
                if swap_match and swap_match.start() > keep_match.end()
                else part
            )
            keep.extend(in_look(slot) for slot in named_slots(kept))
            if not swap_match or swap_match.start() < keep_match.end():
                continue
            part = part[swap_match.start() :]
            swap_match = SWAP.search(part)
        negative = NEGATIVE.search(part)
        if negative and "不要太亮" not in part:
            parsed_memory = make_memory(text if len(segment(text)) == 1 else part, now)
            if parsed_memory.constraint.kind.startswith("avoid_"):
                memory = parsed_memory
                continue
        scene = mention(part, SCENE_ALIASES)
        color = mention(part, COLORS)
        shape = mention(part, SHAPE_ALIASES)
        material = mention(part, MATERIALS)
        constraints = [
            constraint for pattern, constraint in MODIFIERS if re.search(pattern, part)
        ]
        if scene:
            constraints.append(f"scene:{scene}")
        if color:
            constraints.append(f"color:{color}")
        if shape and (swap_match or not constraints):
            constraints.append(f"shape:{shape}")
        if material and not shape:
            constraints.append(f"material:{material}")
        if not (swap_match or constraints):
            continue
        slots = [in_look(slot) for slot in named_slots(part)]
        if not slots and shape:
            target = next(
                (slot for slot, shapes in SHAPES.items() if shape in shapes), None
            )
            if target:
                slots.append(in_look(target))
        if not slots:
            if "warmth:+1" in constraints and "outer" in by_slot:
                slots = [
                    "outer",
                    *(slot for slot in ("top", "onepiece") if slot in by_slot),
                ]
            elif any(rule.startswith(("scene:", "formality:")) for rule in constraints):
                slots = ["shoes", "outer", "top", "onepiece", "bottom"]
            else:
                slots = [
                    next(entry.slot for entry in look.items if entry.role == "core")
                ]
            available = [
                slot
                for slot in slots
                if slot in by_slot and not by_slot[slot].locked and slot not in keep
            ]
            slots = available[:1] or slots[:1]
        for slot in slots:
            changes.setdefault(slot, []).extend(constraints)
    if not keep and not changes and memory is None:
        raise unparsed()
    return Interpretation(
        keep=list(dict.fromkeys(keep)),
        change=[
            Change(slot=slot, constraints=list(dict.fromkeys(conditions)))
            for slot, conditions in changes.items()
        ],
        memory=memory,
        engine="rules",
    )


def satisfies(item: Item, previous: Item, constraints: list[str]) -> bool:
    for constraint in constraints:
        kind, value = constraint.split(":", 1)
        if kind == "scene" and not suits_scene(item, value):
            return False
        if kind == "color" and not color_matches(item, value):
            return False
        if kind == "shape" and not shape_matches(item, value):
            return False
        if kind == "material" and not material_matches(item, value):
            return False
        if kind == "silhouette" and item.silhouette not in (
            {"relaxed", "oversized", "wide"}
            if value == "relaxed"
            else {"fitted", "straight"}
        ):
            return False
        if kind in {"formality", "warmth"} and (
            (getattr(item, kind) - getattr(previous, kind)) * int(value) < 1
        ):
            return False
        if kind == "sheen":
            old = SHEEN.get(previous.materials.sheen.value)
            new = SHEEN.get(item.materials.sheen.value)
            if new is None or (
                old is not None and (new - old) * (1 if value == "up" else -1) < 1
            ):
                return False
            if old is None and new != (2 if value == "up" else 0):
                return False
    return True


def look_brief(
    look: Look, memories: tuple[Memory, ...], rejected: frozenset[str]
) -> Brief:
    return Brief(
        context=look.context,
        mix=look.target_style.mix,
        locked=tuple(entry.item for entry in look.items if entry.locked),
        rejected=rejected,
        memories=memories,
    )


def edit_look(look: Look, interpretation: Interpretation, brief: Brief) -> Modified:
    items = tuple(entry.item for entry in look.items)
    pending: dict[Slot, list[str]] = {
        change.slot: change.constraints for change in interpretation.change
    }
    keep = set(interpretation.keep) | {item.category for item in brief.locked}
    memory: Memory | None = interpretation.memory
    if memory:
        brief = replace(brief, memories=(*brief.memories, memory))
    original = {item.category: item for item in items}
    for item in items:
        layered = warmth_adjustment(item, original, brief.context.weather) is not None
        if hard_reasons(item, brief, layered=layered):
            pending.setdefault(item.category, [])
    diff = []
    core = look.core_item_id
    remaining = {original[slot].id for slot in pending if slot in original}
    for slot, constraints in pending.items():
        current = next((item for item in items if item.category == slot), None)
        if current is None:
            raise AppError(
                409, "slot_unavailable", f"这套搭配没有独立的{SLOT_LABELS[slot]}位置。"
            )
        if slot in keep:
            raise AppError(
                409,
                "locked_conflict",
                f"「{current.name}」需要保留，请先解除锁定或调整指令。",
            )
        remaining.discard(current.id)
        options = []
        for item in BY_SLOT[slot]:
            if item.id == current.id or not satisfies(item, current, constraints):
                continue
            updated = replace_item(items, slot, item)
            report = checks(updated, brief, look.target_style.key)
            if any(
                note.status == "hard_conflict" and remaining.isdisjoint(note.item_ids)
                for note in report.notes
            ):
                continue
            options.append((item, report))
        if not options:
            raise AppError(
                409, "no_alternative", f"「{current.name}」暂时没有符合改动条件的替代。"
            )
        selected, _ = max(
            options,
            key=lambda option: (
                option[1].status == "compatible",
                item_merit(option[0], look.target_style.key, look.tier, brief),
            ),
        )
        items = replace_item(items, slot, selected)
        if core == current.id:
            core = selected.id
        diff.append(Diff(slot=slot, from_id=current.id, to_id=selected.id))
    for note in constraint_notes(items, brief):
        if note.status == "hard_conflict":
            raise AppError(409, "hard_conflict", note.text)
    interpretation = interpretation.model_copy(
        update={
            "change": [
                Change(slot=slot, constraints=rules) for slot, rules in pending.items()
            ],
        }
    )
    return Modified(
        interpretation=interpretation,
        diff=diff,
        look=make_look(
            items, core, brief, look.target_style.key, look.tier, parent=look
        ),
    )
