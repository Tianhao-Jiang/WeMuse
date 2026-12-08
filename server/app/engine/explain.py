from collections import Counter
from dataclasses import replace
from itertools import combinations
from uuid import uuid4

from app.catalog import (
    BY_SLOT,
    CHARTERS,
    META,
    SCENE_LABELS,
    SHAPE_LABELS,
    SILHOUETTE_LABELS,
    STYLE_LABELS,
    TEXTURE_LABELS,
)
from app.engine.check import checks
from app.engine.parse import Brief
from app.engine.rank import item_merit, measurements, select
from app.engine.swap import swap_reason
from app.models import (
    CharterVersion,
    Item,
    Look,
    LookDetails,
    LookItem,
    MaterialEvidence,
    MaterialRelation,
    Scene,
    Slot,
    StyleKey,
    SwapSuggestion,
    TargetStyle,
    Tier,
)

TIER_LABELS = {entry["key"]: entry["label"] for entry in META["tiers"]}


def formula_for(items: tuple[Item, ...]) -> str:
    return " + ".join(SHAPE_LABELS[item.render.shape] for item in items)


def relation(a: Item, b: Item) -> tuple[int, str, str]:
    sheen_a, sheen_b = a.materials.sheen.value, b.materials.sheen.value
    drape_a, drape_b = a.materials.drape.value, b.materials.drape.value
    shape_a, shape_b = a.materials.structure.value, b.materials.structure.value
    weight_a, weight_b = a.materials.weight.value, b.materials.weight.value
    first, second = f"「{a.name}」", f"「{b.name}」"
    if "matte" in {sheen_a, sheen_b} and {sheen_a, sheen_b} & {"soft", "high"}:
        dark, bright = (first, second) if sheen_a == "matte" else (second, first)
        return (
            5,
            "matte_vs_sheen",
            f"{dark}吸收大部分光线，{bright}在转身时留下一层反光。",
        )
    if {drape_a, drape_b} == {"fluid", "stiff"}:
        fluid, firm = (first, second) if drape_a == "fluid" else (second, first)
        return 5, "fluid_vs_stiff", f"{fluid}随步幅摆动，{firm}给边缘一个清楚的停顿。"
    if "structured" in {shape_a, shape_b} and {shape_a, shape_b} & {
        "soft",
        "unstructured",
    }:
        firm, soft = (first, second) if shape_a == "structured" else (second, first)
        return (
            4,
            "soft_vs_structured",
            f"{firm}保留边线，{soft}在转折处服帖，外廓有松紧差。",
        )
    if a.render.texture == b.render.texture:
        texture = TEXTURE_LABELS[a.render.texture]
        return (
            3,
            "texture_echo",
            f"{first}和{second}用同一类{texture}纹理，深浅与面积负责分出主次。",
        )
    if weight_a and weight_b and weight_a != weight_b:
        return (
            3,
            "weight_balance",
            f"{first}与{second}用不同厚薄分出层次，较重的一件负责压住重心。",
        )
    first_texture, second_texture = (
        TEXTURE_LABELS[a.render.texture],
        TEXTURE_LABELS[b.render.texture],
    )
    return (
        1,
        "texture_contrast",
        (
            f"{first}与{second}分别呈现{first_texture}和{second_texture}纹理，"
            "近看可从表面颗粒与接缝分辨层次。"
        ),
    )


def relations(items: tuple[Item, ...], core: Item, citation: str) -> list[MaterialRelation]:
    pairs = [(a, b, *relation(a, b)) for a, b in combinations(items, 2)]
    pairs.sort(key=lambda row: (row[2], core.id in {row[0].id, row[1].id}), reverse=True)
    selected = [pairs[0]]
    if len(pairs) > 1:
        selected.append(next((row for row in pairs[1:] if row[3] != selected[0][3]), pairs[1]))
    else:
        a, b = items
        first, second = (
            TEXTURE_LABELS[a.render.texture],
            TEXTURE_LABELS[b.render.texture],
        )
        selected.append(
            (
                a,
                b,
                0,
                "surface_transition",
                (
                    f"「{a.name}」的{first}在下摆结束，「{b.name}」的{second}从鞋口接上，"
                    "走动时留一段轮廓间隙。"
                ),
            )
        )
    return [
        MaterialRelation(
            a=a.id,
            b=b.id,
            kind=kind,
            text=f"{text}（{citation}）" if not index else text,
        )
        for index, (a, b, _, kind, text) in enumerate(selected)
    ]


def replace_item(items: tuple[Item, ...], slot: Slot, replacement: Item) -> tuple[Item, ...]:
    return tuple(replacement if item.category == slot else item for item in items)


def swap_suggestion(
    items: tuple[Item, ...],
    core: Item,
    brief: Brief,
    style: StyleKey,
    tier: Tier,
) -> SwapSuggestion:
    locked = {item.id for item in brief.locked}
    order = sorted(items, key=lambda item: (item.id in locked, item.id == core.id))
    fallback: SwapSuggestion | None = None
    for current in order:
        unlocked = replace(
            brief, locked=tuple(item for item in brief.locked if item.id != current.id)
        )
        options = [
            (item, checks(replace_item(items, current.category, item), unlocked, style))
            for item in BY_SLOT[current.category]
            if item.id != current.id
        ]
        target, report = max(
            options,
            key=lambda option: (
                option[1].status != "hard_conflict",
                option[1].status == "compatible",
                item_merit(option[0], style, tier, brief),
            ),
        )
        prefix = f"先解锁「{current.name}」。" if current.id in locked else ""
        suggested = SwapSuggestion(
            slot=current.category,
            from_id=current.id,
            to=target,
            reason=prefix + swap_reason(current, target, report, brief.context.scene),
        )
        if report.status != "hard_conflict":
            return suggested
        fallback = fallback or suggested
    assert fallback is not None
    return fallback


def make_look(
    items: tuple[Item, ...],
    core_id: str,
    brief: Brief,
    style: StyleKey,
    tier: Tier,
    *,
    look_id: str | None = None,
    parent: Look | None = None,
) -> Look:
    charter = CHARTERS[style]
    citation = f"{charter.label} {charter.version}"
    core = next(item for item in items if item.id == core_id)
    context = brief.context
    scene = SCENE_LABELS.get(context.scene, "日常")
    locked = {item.id for item in brief.locked}
    outer = next((item for item in items if item.category == "outer"), None)
    body = next(item for item in items if item.category in {"top", "onepiece"})
    bottom = next(item for item in items if item.category in {"bottom", "onepiece"})
    shoes = items[-1]
    palette = list(dict.fromkeys(item.color.hex for item in items))
    if len(palette) < 3 and brief.reference:
        palette = list(dict.fromkeys([*palette, *brief.reference.palette]))
    for color in ("#F3F0EA", "#565454", "#B6AB9E"):
        if len(palette) >= 3:
            break
        if color not in palette:
            palette.append(color)
    layering = (
        f"「{outer.name}」覆在「{body.name}」外，扣起后试举手，检查肩和袖口的余量。"
        if outer
        else f"「{body.name}」直接定上身轮廓，鞋口留一段清楚的边线。"
    )
    if tier == "breakthrough" and style != brief.primary_style:
        support = [item for item in items if item.id != core.id]
        bridge = max(support, key=lambda item: item.styles.get(brief.primary_style, 0.0))
        if bridge.color.family == core.color.family:
            link = f"用{bridge.color.name}接住{core.color.name}，以深浅分出主次"
        elif bridge.render.texture == core.render.texture:
            link = f"两处沿用{TEXTURE_LABELS[core.render.texture]}的表面纹理，让色彩变化集中"
        else:
            link = (
                f"用{bridge.color.name}的{SILHOUETTE_LABELS[bridge.silhouette]}轮廓，"
                f"为{core.color.name}的{TEXTURE_LABELS[core.render.texture]}留出边界"
            )
        layering += (
            f"以「{core.name}」引入{charter.label}，"
            f"由「{bridge.name}」承接{STYLE_LABELS[brief.primary_style]}，{link}。"
        )
    occasion_counts: dict[Scene, int] = {}
    for item in items:
        for occasion in item.occasions:
            occasion_counts[occasion] = occasion_counts.get(occasion, 0) + 1
    occasions = sorted(
        occasion_counts,
        key=lambda key: (key == context.scene, occasion_counts[key]),
        reverse=True,
    )[:4]
    if context.scene and context.scene not in occasions:
        occasions.insert(0, context.scene)
    details = LookDetails(
        silhouette=f"「{body.name}」取{SILHOUETTE_LABELS[body.silhouette]}轮廓，"
        f"下身以「{bottom.name}」的下摆与「{shoes.name}」的鞋口接合。",
        layering=layering,
        occasions=occasions,
        material_evidence=[
            MaterialEvidence(
                item_id=item.id,
                attribute=key,
                value=entry.value,
                evidence=entry.evidence,
            )
            for item in items
            for key in ("composition", "weave", "sheen", "weight", "drape", "structure")
            if (entry := getattr(item.materials, key))
        ],
    )
    return Look(
        id=look_id or str(uuid4()),
        version=parent.version + 1 if parent else 1,
        parent_id=parent.id if parent else None,
        tier=tier,
        title=f"{core.color.name}{scene} · {SHAPE_LABELS[core.render.shape]}",
        target_style=TargetStyle(key=style, label=STYLE_LABELS[style], mix=brief.mix),
        formula=formula_for(items),
        items=[
            LookItem(
                slot=item.category,
                item=item,
                locked=item.id in locked,
                role="core" if item.id == core_id else "support",
            )
            for item in items
        ],
        core_item_id=core_id,
        material_relations=relations(items, core, citation),
        swap_suggestion=swap_suggestion(items, core, brief, style, tier),
        details=details,
        check=checks(items, brief, style),
        score=measurements(items, style, tier, brief),
        palette=palette[:5],
        charter=CharterVersion(series=style, version=charter.version),
        context=context,
    )


def generate(brief: Brief, count: int = 3) -> list[Look]:
    looks = [
        make_look(candidate.items, core_id, candidate.brief, candidate.style, candidate.tier)
        for candidate, core_id in select(brief, count)
    ]
    counts = Counter(look.title for look in looks)
    for look in looks:
        if counts[look.title] > 1:
            look.title += f" · {TIER_LABELS[look.tier]}"
    return looks
