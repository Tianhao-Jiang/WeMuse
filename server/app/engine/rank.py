from dataclasses import dataclass, replace
from itertools import product
from math import dist
from random import Random

from app.catalog import ITEMS, REFERENCE_ROWS, STYLES, TIERS
from app.engine.check import editorial_notes
from app.engine.filter import (
    average_formality,
    can_add_layers,
    constraint_notes,
    eligible,
    hard_reasons,
    interview_formality,
    layer_boots,
    layer_outer,
    outfit_warmth_floor,
    total_warmth,
    warmth_limits,
)
from app.engine.memory import (
    FORMALITY_UP,
    WARMTH_UP,
    explore_styles,
    preference,
    style_accent,
)
from app.engine.parse import Brief, hsv
from app.errors import AppError
from app.models import Item, Score, ScoreKey, Slot, StyleKey, Tier

WEIGHTS: dict[Tier, tuple[int, ...]] = {
    "safe": (30, 15, 14, 12, 17, 10, 2),
    "personal": (28, 13, 10, 19, 11, 10, 9),
    "breakthrough": (20, 17, 9, 10, 10, 8, 26),
}
KEYS: tuple[ScoreKey, ...] = (
    "style",
    "material",
    "silhouette",
    "preference",
    "occasion",
    "color",
    "exploration",
)
TEMPLATE_SHAPES = {
    "urban_minimal": {
        "coat_long",
        "blazer",
        "turtleneck",
        "wide_trousers",
        "loafers",
        "derby",
    },
    "avant_romantic": {
        "leather_jacket",
        "slip_dress",
        "slip_skirt",
        "blouse",
        "tall_boots",
        "mary_janes",
    },
    "quiet_luxury": {
        "coat_long",
        "knit_sweater",
        "wide_trousers",
        "knit_dress",
        "loafers",
    },
    "retro": {
        "shacket",
        "straight_jeans",
        "mini_skirt",
        "leather_jacket",
        "mary_janes",
        "tall_boots",
    },
    "street": {"bomber", "hoodie", "denim_jacket", "cargo_pants", "chunky_sneakers"},
    "athleisure": {"puffer", "shacket", "hoodie", "cargo_pants", "sneakers"},
    "preppy": {"cardigan", "shirt", "polo", "pleated_skirt", "loafers", "mary_janes"},
    "utility": {"trench", "shacket", "cargo_pants", "ankle_boots", "derby"},
}


@dataclass(frozen=True)
class Candidate:
    items: tuple[Item, ...]
    style: StyleKey
    tier: Tier
    score: Score
    core_ids: tuple[str, ...]
    priority: tuple[float, float]
    brief: Brief


def focus_styles(brief: Brief) -> tuple[StyleKey, StyleKey, StyleKey]:
    user_mix = brief.user_mix or brief.mix
    user_order = sorted(user_mix, key=user_mix.__getitem__, reverse=True)
    mix_order = sorted(brief.mix, key=brief.mix.__getitem__, reverse=True)
    primary = brief.primary_style
    styles = list(dict.fromkeys([*user_order, *mix_order, *STYLES]))
    personal = next(style for style in styles if style != primary)
    other_styles = [style for style in styles if style not in {primary, personal}]
    preferred = explore_styles(brief.memories)
    preferred_alternatives = [style for style in other_styles if style in preferred]
    exploration = preferred_alternatives or other_styles
    return primary, personal, exploration[brief.seed % len(exploration)]


def reference_fit(items: tuple[Item, ...], brief: Brief) -> dict[str, float]:
    if not brief.reference:
        return {}
    reference = brief.reference
    detected = {item.category: item for item in reference.detected_items}
    source = reference.source
    row = REFERENCE_ROWS.get(source.reference_id) if source.type == "preset" else None
    originals = (
        {ITEMS[item_id].category: ITEMS[item_id] for item_id in row["detected_item_ids"]}
        if row
        else {}
    )
    fits = {}
    for item in items:
        target = detected.get(item.category)
        if target is None:
            continue
        original = originals.get(item.category)
        if original and original.id == item.id:
            fits[item.id] = 1.0
            continue
        color_distance = dist(
            bytes.fromhex(item.color.hex[1:]), bytes.fromhex(target.color.hex[1:])
        ) / (255 * 3**0.5)
        attributes = [attribute for attribute in target.attributes if attribute.value is not None]
        material = sum(
            getattr(item.materials, attribute.attribute).value == attribute.value
            for attribute in attributes
        ) / max(1, len(attributes))
        same_shape = item.render.shape == target.shape
        fits[item.id] = (
            0.40 * same_shape
            + 0.41 * (1 - color_distance)
            + 0.12 * material * same_shape
            + 0.04
            * (same_shape and original is not None and item.silhouette == original.silhouette)
        )
    return fits


def item_merit(item: Item, style: StyleKey, tier: Tier, brief: Brief) -> float:
    focus = item.styles.get(style, 0)
    user = sum(item.styles.get(key, 0) * weight for key, weight in brief.mix.items())
    scene = brief.context.scene
    pattern = item.render.shape in TEMPLATE_SHAPES[style]
    similarity = 0.0
    if brief.reference and tier == "safe":
        _, saturation, lightness = hsv(item.color.hex)
        similarity = (
            1
            - min(
                abs(saturation - ref_saturation) + abs(lightness - ref_lightness)
                for _, ref_saturation, ref_lightness in map(hsv, brief.reference.palette)
            )
            / 2
        )
        if any(
            detected.category == item.category and detected.shape == item.render.shape
            for detected in brief.reference.detected_items
        ):
            similarity += 0.25
    return (
        0.45 * focus
        + 0.29 * user
        + 0.13 * pattern
        + 0.10 * preference(item, brief.memories)
        + 0.12 * (scene in item.occasions)
        + 0.16 * similarity
        + 0.13 * focus * (tier == "personal")
        + 0.12 * item.styles.get(brief.primary_style, 0) * (tier == "breakthrough")
        + 0.16 * (item.formality - 3) * (scene == "interview" or brief.formality_boost)
        + 0.40 * brief.item_priorities.get(item.id, 0)
    )


def measurements(items: tuple[Item, ...], style: StyleKey, tier: Tier, brief: Brief) -> Score:
    material, layering, occasion_notes, proportion = editorial_notes(items, brief, style)
    scene = brief.context.scene
    pattern_fit = sum(item.render.shape in TEMPLATE_SHAPES[style] for item in items) / len(items)
    focused = sum(item.styles.get(style, 0) for item in items) / len(items)
    base = sum(item.styles.get(brief.primary_style, 0) for item in items) / len(items)
    colors = [hsv(item.color.hex) for item in items]
    accents = sum(s > 0.45 for _, s, _ in colors)
    lightness = [v for _, _, v in colors]
    textures = {item.render.texture for item in items}
    mixed = len({max(item.styles, key=item.styles.__getitem__) for item in items})
    if tier == "breakthrough":
        anchor = max(items, key=lambda item: item.styles.get(style, 0))
        bridge = max(item.styles.get(brief.primary_style, 0) for item in items if item != anchor)
        style_fit = (
            0.42 * focused + 0.24 * pattern_fit + 0.34 * (anchor.styles.get(style, 0) * bridge)
        )
    else:
        style_fit = 0.64 * focused + 0.36 * pattern_fit
    occasion_fit = sum(
        0.95 if scene in item.occasions else 0.68 if scene is None else 0.40 for item in items
    ) / len(items)
    if scene == "interview" or brief.formality_boost:
        occasion_fit = 0.55 * occasion_fit + 0.45 * (
            sum(item.formality for item in items) / (5 * len(items))
        )
    values = (
        style_fit,
        max(0.05, 0.66 + 0.11 * min(len(textures) - 1, 3) - 0.24 * len(material)),
        max(0.05, 0.95 - 0.25 * len(layering) - 0.18 * len(proportion)),
        sum(preference(item, brief.memories) for item in items) / len(items),
        max(0.05, occasion_fit - 0.12 * len(occasion_notes)),
        min(
            1.0,
            0.72
            + 0.18 * (max(lightness) - min(lightness))
            + 0.10 * (accents == 1)
            - 0.16 * max(0, accents - 1),
        ),
        min(1.0, 0.21 * mixed + 0.14 * min(focused, base) + 0.09 * (accents == 1)),
    )
    return Score(
        total=round(sum(value * weight for value, weight in zip(values, WEIGHTS[tier])), 2),
        breakdown={key: round(value * 100, 2) for key, value in zip(KEYS, values)},
    )


def candidate_pool(
    brief: Brief,
    tier: Tier,
    style: StyleKey,
    pools: dict[str, tuple[Item, ...]],
) -> list[Candidate]:
    randomizer = Random(f"{brief.seed}:{tier}")
    locked = {item.category for item in brief.locked}
    locked_ids = {item.id for item in brief.locked}
    weather = brief.context.weather
    fidelity = reference_fit(tuple(ITEMS.values()), brief) if tier == "safe" else {}
    reference_shapes = (
        {(item.category, item.shape) for item in brief.reference.detected_items}
        if brief.reference and tier == "safe"
        else set()
    )
    layering_ids = {
        item.id
        for item in ITEMS.values()
        if (item.id in locked_ids or (item.category, item.render.shape) in reference_shapes)
        and can_add_layers(item, weather)
        and not hard_reasons(item, brief, layered=True)
    }
    pools = {
        slot: (
            items
            if slot in locked
            else (
                *items,
                *(
                    item
                    for item in ITEMS.values()
                    if item.category == slot and item.id in layering_ids
                ),
            )
        )
        for slot, items in pools.items()
    }
    merit = {
        item.id: item_merit(item, style, tier, brief) for pool in pools.values() for item in pool
    }
    recall = {
        slot: sorted(
            items,
            key=lambda item: (
                fidelity.get(item.id, 0),
                merit[item.id] + randomizer.uniform(-0.14, 0.14),
            ),
            reverse=True,
        )[:5]
        for slot, items in pools.items()
    }
    for slot, items in pools.items():
        # Shortlists by style can miss the pieces that make an outfit meet today's floors.
        if brief.minimum_formality:
            formal = sorted(items, key=lambda item: (item.formality, merit[item.id]), reverse=True)
            recall[slot].extend(item for item in formal[:3] if item not in recall[slot])
        if brief.minimum_warmth is not None:
            warm = sorted(items, key=lambda item: (item.warmth, merit[item.id]), reverse=True)
            recall[slot].extend(item for item in warm[:3] if item not in recall[slot])
    if layering_ids:
        for slot, supports_layering in (("outer", layer_outer), ("shoes", layer_boots)):
            recall[slot].extend(
                item
                for item in pools[slot]
                if item not in recall[slot] and supports_layering(item, weather)
            )
    layouts = []
    if "onepiece" not in locked:
        layouts.append(("top", "bottom", "shoes"))
    if not {"top", "bottom"} & locked:
        layouts.append(("onepiece", "shoes"))
    needs_outer = "outer" in locked or "outer" in warmth_limits(weather)
    if not needs_outer and not pools["outer"]:
        outer_choices = [None]
    elif needs_outer:
        outer_choices = recall["outer"]
    else:
        outer_choices = [*recall["outer"], None]
    explore_focus = bool(
        brief.minimum_formality or brief.minimum_warmth is not None
    ) and style in explore_styles(brief.memories)
    candidates = []
    for layout in layouts:
        for outfit in product(outer_choices, *(recall[slot] for slot in layout)):
            items = tuple(item for item in outfit if item is not None)
            if brief.context.scene == "interview" and not interview_formality(items):
                continue
            if brief.minimum_formality and average_formality(items) < brief.minimum_formality:
                continue
            if brief.minimum_warmth is not None and total_warmth(items) < outfit_warmth_floor(
                items, brief
            ):
                continue
            if any(item.id in layering_ids for item in items) and any(
                note.status == "hard_conflict" for note in constraint_notes(items, brief)
            ):
                continue
            if explore_focus and style_accent(items, style) is None:
                continue
            score = measurements(items, style, tier, brief)
            scene_bonus = (
                12 * sum(brief.item_priorities.get(item.id, 0) for item in items)
                if brief.item_priorities
                else 0
            )
            reference_score = sum(
                fidelity.get(item.id, 0) * (2 if item.category == "onepiece" else 1)
                for item in items
            )
            core = sorted(
                items,
                key=lambda item: (
                    fidelity.get(item.id, 0) * (2 if item.category == "onepiece" else 1),
                    item.id not in locked_ids,
                    merit[item.id]
                    + (0.25 if item.category == "onepiece" else 0)
                    + (0.35 * item.styles.get(style, 0) if tier == "breakthrough" else 0)
                    + (0.13 if tier == "breakthrough" and item.color.family == "bright" else 0)
                    - (0.10 if item.category == "shoes" else 0),
                ),
                reverse=True,
            )
            candidates.append(
                Candidate(
                    items=items,
                    style=style,
                    tier=tier,
                    score=score,
                    core_ids=tuple(item.id for item in core),
                    priority=(
                        reference_score,
                        score.total + scene_bonus + randomizer.uniform(-5, 5),
                    ),
                    brief=brief,
                )
            )
    return sorted(candidates, key=lambda row: row.priority, reverse=True)


def occupied_slots(items: tuple[Item, ...]) -> dict[Slot, str]:
    slots = {item.category: item.id for item in items}
    if dress := slots.pop("onepiece", None):
        slots["top"] = slots["bottom"] = dress
    return slots


def pick_outfits(
    brief: Brief,
    count: int,
    minimums: tuple[tuple[float, int | None], ...] | None = None,
) -> list[tuple[Candidate, str]] | None:
    limits = minimums or ((0.0, None),) * count
    if any(warmth is not None for _, warmth in limits):
        brief = replace(brief, minimum_warmth=0)
    for item in brief.locked:
        layered = brief.reference is not None and can_add_layers(item, brief.context.weather)
        reasons = hard_reasons(item, brief, layered=layered)
        if reasons:
            raise AppError(409, "locked_conflict", reasons[0])
    pools = eligible(brief)
    lists = []
    for tier, style, (formality, warmth) in zip(TIERS[:count], focus_styles(brief), limits):
        tier_brief = replace(brief, minimum_formality=formality, minimum_warmth=warmth)
        candidates = candidate_pool(tier_brief, tier, style, pools)
        if not candidates:
            return None
        lists.append([(candidate, occupied_slots(candidate.items)) for candidate in candidates])
    outer_locked = any(item.category == "outer" for item in brief.locked)

    def distinct(
        index: int,
        chosen: list[tuple[Candidate, str]],
        positions: list[dict[Slot, str]],
    ) -> list[tuple[Candidate, str]] | None:
        if index == count:
            return chosen
        used = {core for _, core in chosen}
        for candidate, slots in lists[index]:
            outer = slots.get("outer")
            if (
                count == 3
                and index == 2
                and outer
                and not outer_locked
                and all(outer == other.get("outer") for other in positions)
            ):
                continue
            if any(
                sum(slots.get(slot) != other.get(slot) for slot in slots.keys() | other.keys()) < 2
                for other in positions
            ):
                continue
            for core in candidate.core_ids:
                if core not in used:
                    found = distinct(index + 1, [*chosen, (candidate, core)], [*positions, slots])
                    if found is not None:
                        return found
        return None

    return distinct(0, [], [])


def select(brief: Brief, count: int = 3) -> list[tuple[Candidate, str]]:
    adjustments = {
        memory.constraint.value
        for memory in brief.memories
        if memory.scope == "today" and memory.constraint.kind == "other"
    } & {FORMALITY_UP, WARMTH_UP}
    picked = (
        select_with_today_floors(brief, count, adjustments)
        if adjustments
        else pick_outfits(brief, count)
    )
    if not picked:
        raise AppError(
            409,
            "no_compatible_looks",
            "现有目录无法凑齐所需套数，请放宽锁定或排除条件。",
        )
    return picked


def select_with_today_floors(
    brief: Brief, count: int, adjustments: set[str]
) -> list[tuple[Candidate, str]] | None:
    neutral = replace(
        brief,
        mix=brief.base_mix or brief.mix,
        memories=tuple(memory for memory in brief.memories if memory.scope != "explore"),
    )

    def without(*values: str) -> Brief:
        return replace(
            neutral,
            memories=tuple(
                memory
                for memory in neutral.memories
                if not (
                    memory.scope == "today"
                    and memory.constraint.kind == "other"
                    and memory.constraint.value in values
                )
            ),
        )

    baseline = pick_outfits(without(*adjustments), count)
    formal = FORMALITY_UP in adjustments
    warm = WARMTH_UP in adjustments
    scene_formality = 0.0
    if formal:
        scene_formality = 4.0 if brief.context.scene in {"commute", "interview"} else 3.0
    outfits = [candidate.items for candidate, _ in baseline] if baseline else [()] * count
    base_formality = tuple(
        max(scene_formality, average_formality(items)) if formal and items else scene_formality
        for items in outfits
    )
    base_warmth = tuple(total_warmth(items) if warm else None for items in outfits)
    extra_warmth = tuple(warmth + 1 if warmth is not None else None for warmth in base_warmth)
    scene_formalities = (scene_formality,) * count
    no_formality = (0.0,) * count
    no_warmth = (None,) * count
    weather_warmth = (0 if warm else None,) * count

    def at_floors(
        ranking: Brief,
        *profiles: tuple[tuple[float, ...], tuple[int | None, ...]],
    ) -> list[tuple[Candidate, str]] | None:
        for formality, warmth in dict.fromkeys(profiles):
            if picked := pick_outfits(ranking, count, tuple(zip(formality, warmth))):
                return picked
        return None

    formality_only = (
        at_floors(without(WARMTH_UP), (base_formality, no_warmth), (scene_formalities, no_warmth))
        if formal
        else None
    )
    warmth_only = (
        at_floors(
            without(FORMALITY_UP),
            (no_formality, extra_warmth),
            (no_formality, base_warmth),
            (no_formality, weather_warmth),
        )
        if warm
        else None
    )
    if len(adjustments) == 1 and brief.memories == neutral.memories:
        return formality_only if formal else warmth_only
    solo_formality = (
        tuple(average_formality(candidate.items) for candidate, _ in formality_only)
        if formality_only
        else base_formality
    )
    solo_warmth = (
        tuple(total_warmth(candidate.items) for candidate, _ in warmth_only)
        if warmth_only
        else extra_warmth
    )
    near_solo_formality = tuple(max(scene_formality, value - 0.25) for value in solo_formality)
    profiles = (
        (solo_formality, solo_warmth),
        (near_solo_formality, solo_warmth),
        (base_formality, extra_warmth),
        (base_formality, base_warmth),
        (scene_formalities, solo_warmth),
        (scene_formalities, weather_warmth),
    )
    for profile in dict.fromkeys(profiles):
        # Explore can change the shortlist, so check the same floors without it before relaxing.
        if picked := at_floors(brief, profile):
            return picked
        if brief.memories != neutral.memories and (picked := at_floors(neutral, profile)):
            return picked
    return None
