from collections import Counter
from functools import lru_cache
from uuid import uuid4

from app.catalog import (
    BREAKDOWN_ROWS,
    CHARTERS,
    DECK_ROWS,
    ITEMS,
    REFERENCE_ROWS,
    REFERENCES,
    STYLE_LABELS,
    STYLES,
)
from app.engine.explain import make_look
from app.engine.parse import Brief, blend, normalized
from app.errors import AppError
from app.models import (
    Breakdown,
    Indicators,
    Look,
    LookContext,
    MuseDeckCard,
    MuseRequest,
    StyleCard,
    StyleKey,
)

CARD_LANGUAGE: dict[StyleKey, tuple[str, list[str], list[str], list[str]]] = {
    "urban_minimal": (
        "冷调极简",
        ["直线", "低光泽", "同色深浅"],
        ["羊毛呢", "细针织"],
        ["大面积亮色"],
    ),
    "avant_romantic": (
        "低光浪漫",
        ["斜裁", "局部反光", "柔硬对照"],
        ["斜裁软缎", "薄纱"],
        ["两处大面积镜面"],
    ),
    "quiet_luxury": ("暖调静奢", ["细针", "绒面", "暖中性色"], ["羊绒", "绒面革"], ["过密花纹"]),
    "retro": ("旧色复古", ["曲线鞋楦", "旧色", "领口细节"], ["灯芯绒", "牛仔"], ["多处复古印花"]),
    "street": ("宽肩街头", ["宽肩", "松量", "短摆"], ["牛仔", "毛圈棉"], ["紧绷内搭"]),
    "athleisure": ("轻壳运动", ["弹性", "轻壳", "束口"], ["尼龙", "毛圈棉"], ["鞋底过重"]),
    "preppy": ("褶线学院", ["领尖", "细褶", "窄鞋头"], ["花呢", "府绸"], ["领口和裙摆同时堆褶"]),
    "utility": ("哑面工装", ["收束", "工具袋", "低反光"], ["斜纹棉", "高密尼龙"], ["口袋分布过密"]),
}
SECONDARY_NAMES = {
    "urban_minimal": "线条控",
    "avant_romantic": "明暗对照",
    "quiet_luxury": "材质控",
    "retro": "旧色细节",
    "street": "放松廓形",
    "athleisure": "轻量层次",
    "preppy": "褶线细节",
    "utility": "机能层次",
}


@lru_cache(maxsize=1)
def deck() -> dict[str, MuseDeckCard]:
    cards = {}
    for row in DECK_ROWS:
        items = tuple(ITEMS[item_id] for item_id in row["item_ids"])
        brief = Brief(context=LookContext(scene=row["scene"], weather=None), mix=row["style_mix"])
        core = next((item for item in items if item.category == "onepiece"), items[0])
        look = make_look(
            items, core.id, brief, brief.primary_style, "personal", look_id=f"look_{row['id']}"
        )
        cards[row["id"]] = MuseDeckCard(
            id=row["id"],
            title=row["title"],
            look=look,
            style_mix=row["style_mix"],
            tags=row["tags"],
        )
    return cards


@lru_cache(maxsize=1)
def breakdowns() -> dict[str, Breakdown]:
    result = {}
    for row in BREAKDOWN_ROWS:
        reference = REFERENCES[row["reference_id"]]
        # The breakdown look mirrors the photo it explains, so it is built from the reference's items.
        ref_items = tuple(ITEMS[i] for i in REFERENCE_ROWS[row["reference_id"]]["detected_item_ids"])
        brief = Brief(context=LookContext(scene=None, weather=None), mix=reference.style_mix)
        core = next((i for i in ref_items if i.category in ("onepiece", "outer")), ref_items[0])
        look = make_look(
            ref_items, core.id, brief, brief.primary_style, "personal", look_id=f"look_{row['id']}"
        )
        result[row["id"]] = Breakdown(
            id=row["id"],
            kind=row["kind"],
            title=row["title"],
            subject=row["subject"],
            image_url=reference.image_url,
            palette=reference.palette,
            indicators=Indicators.model_validate(row["indicators"]),
            lessons=row["lessons"],
            look=look,
        )
    return result


def public_look(look_id: str) -> Look | None:
    if look_id.startswith("look_deck_"):
        card = deck().get(look_id.removeprefix("look_"))
        return card.look if card else None
    if look_id.startswith("look_breakdown_"):
        found = breakdowns().get(look_id.removeprefix("look_"))
        return found.look if found else None
    if look_id.startswith("look_editorial_"):
        return next(
            (look for looks in series_looks().values() for look in looks if look.id == look_id),
            None,
        )
    return None


def build_card(request: MuseRequest) -> StyleCard:
    weights = {"like": 1, "try": 0.6, "dislike": -0.7}
    votes = {vote.card_id: vote.vote for vote in request.votes}
    if len(votes) != len(request.votes):
        raise AppError(400, "duplicate_vote", "同一张卡片只能保留一次表态。")
    scores: dict[StyleKey, float] = dict.fromkeys(STYLES, 0.12)
    favor = Counter()
    avoid = Counter()
    for card_id, vote in votes.items():
        card = deck().get(card_id)
        if card is None:
            raise AppError(404, "not_found", "没有找到投票里的风格卡。")
        for key, share in card.style_mix.items():
            scores[key] += weights[vote] * share
        if vote == "dislike":
            avoid.update(card.tags)
        else:
            favor.update({tag: weights[vote] for tag in card.tags})
    vote_mix = normalized({key: max(0.015, score) for key, score in scores.items()})
    mix = (
        (blend(vote_mix, request.slider_mix, 0.65) if votes else normalized(request.slider_mix))
        if request.slider_mix and any(request.slider_mix.values())
        else vote_mix
    )
    ordered = sorted(mix, key=mix.__getitem__, reverse=True)
    main = ordered[0]
    second = ordered[1] if len(ordered) > 1 else main
    name, keywords, materials, avoids = CARD_LANGUAGE[main]
    anchor = max(deck().values(), key=lambda card: card.style_mix.get(main, 0))
    name = f"{name} · {SECONDARY_NAMES[second] if second != main else '材质控'}"
    if main == "urban_minimal" and second == "quiet_luxury":
        name = "冷调极简 · 材质控"
    formula = CHARTERS[main].typical_combos[0]
    return StyleCard(
        id=str(uuid4()),
        name=name,
        mix=mix,
        keywords=list(
            dict.fromkeys(
                [
                    *keywords[:2],
                    *(tag for tag, _ in favor.most_common(2)),
                    keywords[-1],
                ]
            )
        ),
        palette=anchor.look.palette,
        loved_materials=materials,
        avoid=list(dict.fromkeys([*avoids, *(tag for tag, _ in avoid.most_common(2))])),
        signature_formula=formula,
        summary=f"你的搭配以{STYLE_LABELS[main]}为底，优先看{keywords[0]}与{keywords[1]}。"
        f"从{formula.replace(' + ', '、')}试起，把变化留给一处面料或鞋口。",
    )


@lru_cache(maxsize=1)
def series_looks() -> dict[StyleKey, list[Look]]:
    recipes = {
        "urban_minimal": [
            ["outer_01", "top_15", "bottom_01", "shoes_01"],
            ["outer_08", "top_05", "bottom_07", "shoes_22"],
            ["outer_05", "top_24", "bottom_05", "shoes_04"],
            ["outer_10", "top_14", "bottom_12", "shoes_11"],
        ],
        "avant_romantic": [
            ["outer_03", "top_22", "bottom_12", "shoes_17"],
            ["outer_13", "top_21", "bottom_01", "shoes_11"],
            ["outer_20", "onepiece_01", "shoes_20"],
            ["outer_08", "top_17", "bottom_03", "shoes_18"],
        ],
    }
    results = {}
    for style, recipe in recipes.items():
        looks = []
        for number, ids in enumerate(recipe, 1):
            items = tuple(ITEMS[item_id] for item_id in ids)
            brief = Brief(
                context=LookContext(scene=CHARTERS[style].target_scenes[0], weather=None),
                mix={style: 1.0},
            )
            core = items[0] if style == "urban_minimal" else items[1]
            looks.append(
                make_look(
                    items,
                    core.id,
                    brief,
                    style,
                    "personal" if style == "urban_minimal" else "breakthrough",
                    look_id=f"look_editorial_{style}_{number}",
                )
            )
        results[style] = looks
    return results
