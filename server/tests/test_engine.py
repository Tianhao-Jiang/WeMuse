from collections import Counter
from dataclasses import replace
from datetime import datetime, timedelta
from itertools import combinations

import pytest

from app.catalog import CHARTERS, ITEMS, SHAPE_LABELS, SHAPES, STYLES
from app.editorial import deck
from app.engine.check import checks
from app.engine.explain import generate
from app.engine.filter import hard_reasons, warmth_limits
from app.engine.memory import (
    SHANGHAI,
    active_memories,
    make_memory,
    shape_matches,
)
from app.engine.nl import parse_instruction, satisfies
from app.engine.parse import Brief, brief_for
from app.errors import AppError
from app.models import GenerateRequest, LookContext, Weather

NOW = datetime(2026, 12, 8, 23, 45, tzinfo=SHANGHAI)


def test_catalog_covers_taxonomy_and_charters():
    category_counts = Counter(item.category for item in ITEMS.values())
    assert all(
        category_counts[key] >= count
        for key, count in {
            "outer": 18,
            "top": 22,
            "bottom": 20,
            "onepiece": 8,
            "shoes": 20,
        }.items()
    )
    evidence = Counter()
    style_coverage = set()
    for item in ITEMS.values():
        assert item.render.shape in SHAPES[item.category]
        if item.render.shape == "denim_jacket":
            assert item.render.texture == "denim"
        for attribute in item.materials.model_dump().values():
            evidence[attribute["evidence"]] += 1
            assert (attribute["value"] is None) == (attribute["evidence"] == "unknown")
        style_coverage.update(item.styles)
    assert style_coverage == set(STYLES)
    for key, expected in {
        "verified": 0.40,
        "user_described": 0.20,
        "image_inferred": 0.25,
        "unknown": 0.15,
    }.items():
        assert abs(evidence[key] / evidence.total() - expected) < 0.045
    for key in ("urban_minimal", "avant_romantic"):
        assert len(CHARTERS[key].typical_combos) >= 4
        assert len(CHARTERS[key].counter_examples) >= 3
        assert len(CHARTERS[key].break_conditions) >= 3


def test_generation_filters_hard_constraints_and_separates_tiers(generation):
    generation["source"]["scene"] = "interview"
    generation["weather"] = {
        "city": "Beijing",
        "temp_c": 2,
        "condition": "snow",
        "label": "雪 2°C",
    }
    generation["locked_item_ids"] = ["outer_01"]
    generation["reject_item_ids"] = ["top_10"]
    memory = make_memory("我一直不穿紧身裤", NOW)
    brief = brief_for(GenerateRequest.model_validate(generation), (memory,))
    looks = generate(brief)
    assert [look.tier for look in looks] == ["safe", "personal", "breakthrough"]
    assert len({look.core_item_id for look in looks}) == 3
    outfits = [{entry.item.id for entry in look.items} for look in looks]
    assert all(len(a ^ b) >= 3 for a, b in combinations(outfits, 2))
    for look in looks:
        assert look.items[0].item.id == "outer_01" and look.items[0].locked
        assert look.check.status != "hard_conflict"
        assert len(look.material_relations) == 2
        assert look.charter.version == CHARTERS[look.target_style.key].version
        assert sorted(entry.slot for entry in look.items) and look.items[-1].slot == "shoes"
        assert look.swap_suggestion.to.id in ITEMS
        assert look.swap_suggestion.to.id != look.swap_suggestion.from_id
        for entry in look.items:
            item = entry.item
            assert item.warmth >= warmth_limits(brief.context.weather)[entry.slot]
            assert item.formality >= 3 and item.id != "top_10"
            assert item.render.texture != "suede" and not shape_matches(item, "slim_trousers")
        assert sum(entry.item.formality for entry in look.items) >= 4 * len(look.items)


@pytest.mark.parametrize("seed", [0, 1, 7, 13])
def test_outfits_vary_at_least_two_positions_and_outerwear(generation, seed):
    brief = brief_for(GenerateRequest.model_validate({**generation, "seed": seed}), ())
    looks = generate(brief)
    assert len({look.core_item_id for look in looks}) == 3
    positions = []
    for look in looks:
        slots = {entry.slot: entry.item.id for entry in look.items}
        if "onepiece" in slots:
            slots["top"] = slots["bottom"] = slots.pop("onepiece")
        positions.append(slots)
    assert len({slots.get("outer") for slots in positions}) >= 2
    for a, b in combinations(positions, 2):
        assert sum(a.get(slot) != b.get(slot) for slot in a.keys() | b.keys()) >= 2


def test_generation_does_not_fall_back_to_one_position_difference(generation):
    request = GenerateRequest.model_validate(
        {**generation, "locked_item_ids": ["outer_04", "top_24", "bottom_02"]}
    )
    with pytest.raises(AppError) as error:
        generate(brief_for(request, ()))
    assert error.value.code == "no_compatible_looks"


def test_interview_titles_name_distinct_cores_with_shared_outerwear(generation):
    generation["source"]["scene"] = "interview"
    generation["locked_item_ids"] = ["outer_04"]
    looks = generate(brief_for(GenerateRequest.model_validate(generation), ()))
    assert len({look.title for look in looks}) == 3
    for look in looks:
        assert look.items[0].item.id == "outer_04"
        core = ITEMS[look.core_item_id]
        assert core.category != "outer"
        assert look.title == f"{core.color.name}面试 · {SHAPE_LABELS[core.render.shape]}"


def test_commute_shoes_reject_a_tagged_formal_stiletto_boot():
    tall_boot = ITEMS["shoes_17"]
    assert "commute" in tall_boot.occasions and tall_boot.formality >= 3
    assert not satisfies(tall_boot, ITEMS["shoes_15"], ["scene:commute"])
    assert satisfies(ITEMS["shoes_04"], tall_boot, ["scene:commute"])
    assert satisfies(ITEMS["shoes_22"], tall_boot, ["scene:commute"])


def test_interview_check_requires_formality_across_the_outfit():
    items = tuple(ITEMS[key] for key in ("outer_14", "top_20", "bottom_20", "shoes_14"))
    assert all(item.formality >= 3 for item in items)
    brief = Brief(context=LookContext(scene="interview", weather=None), mix={"street": 1})
    report = checks(items, brief, "street")
    assert report.status == "hard_conflict"
    assert any("平均正式度至少为 4 级" in note.text for note in report.notes)


def test_seed_is_stable_and_changes_outfits(generation):
    brief = brief_for(GenerateRequest.model_validate(generation), ())

    def ids(brief):
        return [
            (look.core_item_id, [entry.item.id for entry in look.items]) for look in generate(brief)
        ]

    first = ids(brief)
    assert first == ids(brief)
    assert sum(a != b for a, b in zip(first, ids(replace(brief, seed=1)))) >= 2


def test_hard_conflict_explains_cold_and_rain():
    weather = Weather(city="Beijing", temp_c=2, condition="rain", label="雨 2°C")
    brief = Brief(
        context=LookContext(scene="interview", weather=weather),
        mix={"urban_minimal": 1},
    )
    assert "保暖" in hard_reasons(ITEMS["top_01"], brief)[0]
    assert any("水痕" in reason for reason in hard_reasons(ITEMS["shoes_03"], brief))
    assert any("正式度" in reason for reason in hard_reasons(ITEMS["shoes_08"], brief))
    open_toe = ITEMS["shoes_11"].model_copy(update={"tags": ["露趾"]})
    assert any("鞋头露趾" in reason for reason in hard_reasons(open_toe, brief))
    assert "至少要 5 级" in hard_reasons(ITEMS["outer_07"], brief)[0]
    with pytest.raises(AppError, match="保暖"):
        generate(replace(brief, locked=(ITEMS["top_01"],)))


def test_check_explains_sleeve_allowance():
    items = tuple(ITEMS[key] for key in ("outer_07", "top_11", "bottom_01", "shoes_01"))
    brief = Brief(context=LookContext(scene="commute", weather=None), mix={"urban_minimal": 1})
    report = checks(items, brief, "urban_minimal")
    assert report.status == "conditional_tension"
    assert any("袖口" in note.text and items[1].name in note.text for note in report.notes)


@pytest.mark.parametrize(
    ("instruction", "keep", "slot", "constraint"),
    [
        ("保留外套，换成适合通勤的鞋", ["outer"], "shoes", "scene:commute"),
        ("留着外套，换一双酒红色的鞋", ["outer"], "shoes", "color:酒红"),
        ("外套不动，把鞋换成短靴", ["outer"], "shoes", "shape:ankle_boots"),
        ("鞋子别动，换件藏青色上衣", ["shoes"], "top", "color:藏青"),
        ("换一条阔腿裤", [], "bottom", "shape:wide_trousers"),
        ("外套暖和一点", [], "outer", "warmth:+1"),
        ("上装正式一点", [], "top", "formality:+1"),
        ("鞋亮一点", [], "shoes", "sheen:up"),
        ("外套低调一点", [], "outer", "sheen:down"),
        ("鞋换成适合面试的", [], "shoes", "scene:interview"),
        ("保留外套和鞋，换件灰色内搭", ["outer", "shoes"], "top", "color:灰"),
        ("换件亚麻上衣", [], "top", "material:亚麻"),
        ("裤子宽松些", [], "bottom", "silhouette:relaxed"),
        ("外套薄一点", [], "outer", "warmth:-1"),
    ],
)
def test_nl_commands(instruction, keep, slot, constraint):
    result = parse_instruction(instruction, deck()["deck_01"].look, NOW)
    assert result.keep == keep
    assert constraint in next(change.constraints for change in result.change if change.slot == slot)


@pytest.mark.parametrize(
    ("text", "scope", "kind", "value"),
    [
        ("今天不想穿黑色", "today", "avoid_color", "黑"),
        ("今日别穿麂皮", "today", "avoid_material", "麂皮"),
        ("一直不穿紧身裤", "long_term", "avoid_shape", "slim_trousers"),
        ("再也不穿窄脚裤", "long_term", "avoid_shape", "slim_trousers"),
        ("永远不要羊毛", "long_term", "avoid_material", "羊毛"),
        ("我从不穿高跟鞋", "long_term", "avoid_shape", "pumps"),
        ("想试试先锋浪漫", "explore", "prefer_style", "avant_romantic"),
        ("想尝试酒红", "explore", "prefer_color", "酒红"),
        ("不要黑色", "today", "avoid_color", "黑"),
    ],
)
def test_memory_scopes(text, scope, kind, value):
    memory = make_memory(text, NOW)
    assert (memory.scope, memory.constraint.kind, memory.constraint.value) == (
        scope,
        kind,
        value,
    )
    if scope == "today":
        assert memory.expires_at == "2026-12-09T00:00:00+08:00"
        assert active_memories([memory], NOW + timedelta(minutes=10)) == (memory,)
        assert active_memories([memory], NOW + timedelta(minutes=15)) == ()
    else:
        assert memory.expires_at is None


def test_unparsed_message_has_examples():
    with pytest.raises(AppError) as error:
        parse_instruction("啊这", deck()["deck_01"].look, NOW)
    assert error.value.status == 400 and error.value.code == "unparsed"
    assert error.value.message.count("「") == 3
