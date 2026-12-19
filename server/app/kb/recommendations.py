from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

from app.kb.appearance import requested_item_label
from app.kb.dupes import cosine, signature_items
from app.kb.projection import citation_ids, unique
from app.kb.retrieval import recent_looks
from app.kb.taxonomy import FORMAL_STYLE_WEIGHTS, SCENES, STYLE_NAMES, shape_label
from app.kb.views import Views
from app.kb.wear import scene_wear
from app.models import Item

SCENE_STYLES = {
    "commute": ("minimal", "office_siren", "clean_fit"),
    "interview": ("minimal", "quiet_luxury", "office_siren"),
    "campus": ("preppy", "korean_casual", "clean_fit"),
    "concert": ("stage_party", "sweet_cool", "streetwear"),
    "stage": ("stage_party", "balletcore", "avant_garde"),
    "runway": ("avant_garde", "classic_luxury", "retro_glam"),
    "date": ("french_chic", "korean_casual", "sweet_cool"),
    "weekend": ("clean_fit", "workwear", "korean_casual"),
    "travel": ("minimal", "gorpcore", "athleisure"),
    "airport": ("clean_fit", "athleisure", "minimal"),
    "party": ("stage_party", "retro_glam", "classic_luxury"),
    "outdoor": ("gorpcore", "techwear", "workwear"),
    "sport": ("athleisure", "techwear", "gorpcore"),
    "photo_shoot": ("retro_glam", "avant_garde", "balletcore"),
}


@dataclass(frozen=True)
class RecommendationIntent:
    basis: Literal["no_source", "partial_source"]
    scene: str | None
    style: str | None
    person_id: str | None
    budget: int | None
    gender: str | None
    target: dict
    style_weights: dict | None
    month: int
    destination: bool
    formal: bool


def person_styles(
    v: Views, person_id: str | None, *, external: bool = False
) -> list[str]:
    if not person_id:
        return []
    from_day = (v.s.now.date() - timedelta(days=180)).isoformat()
    looks = recent_looks(
        v,
        [
            look
            for look in v.looks.values()
            if look["person_id"] == person_id
            and (look["date"] or "") >= from_day
            and look["verification"] in {"verified", "reported"}
            and (
                not external
                or set(citation_ids(v.s.fact(look["id"], "/identity"))) <= v.s.external
            )
        ],
    )
    return unique([tag for look in looks[:2] for tag in look["style_tags"]])[:3]


def recommendation_brands(
    v: Views,
    intent: RecommendationIntent,
    styles: list[str],
    *,
    brand_list: dict | None,
    external: bool = False,
) -> list[str]:
    scene = intent.scene or ("travel" if intent.destination else None)
    weights = (intent.style_weights or {}) | {
        tag: 1 / (1 + index)
        for index, tag in enumerate(styles or SCENE_STYLES.get(scene, ()))
    }
    if intent.style:
        weights[intent.style] = 1.0
    preferred = {
        row["brand"]["id"]: index
        for index, row in enumerate(brand_list["brands"] if brand_list else [])
    }
    category, shape = intent.target["category"], intent.target["subcategory"]
    if not (scene or weights or category or intent.budget is not None):
        return []
    ranked = []
    for key in v.s.of("brand"):
        data = v.s.records[key]
        if (
            data["status"] == "paused"
            or intent.gender
            and data["gender_focus"] not in {intent.gender, "unisex"}
            or external
            and not set(citation_ids(v.s.fact(key, "/identity"))) <= v.s.external
        ):
            continue
        brand = v.brand(key)
        band = brand["price_band_cny"]
        if intent.budget is not None and (
            not band or band["min_minor"] > intent.budget * 100
        ):
            continue
        if category and category not in brand["categories"]:
            continue
        score = (
            formal_brand_score(data["style_vec"])
            if intent.formal
            else cosine(weights, data["style_vec"])
        )
        scene_match = scene in brand["scene_tags"]
        shape_match = bool(
            shape
            and any(item["subcategory"] == shape for item in signature_items(v, brand))
        )
        if weights and not (score or scene_match or category):
            continue
        if intent.formal and score <= 0:
            continue
        ranked.append(
            (
                preferred.get(key, len(preferred)),
                not shape_match,
                not scene_match,
                -score,
                key,
            )
        )
    return [key for *_, key in sorted(ranked)[:12]]


def formal_brand_score(vector: dict[str, float]) -> float:
    return sum(
        vector.get(axis, 0) * weight for axis, weight in FORMAL_STYLE_WEIGHTS.items()
    ) - 0.5 * vector.get("streetwear", 0)


def outfit_reason(items: list[Item]) -> str:
    labels = {
        item.category: shape_label(item.category, item.render.shape) for item in items
    }
    framing = f"用{labels['outer']}定外层轮廓，" if "outer" in labels else ""
    center = (
        f"让{labels['onepiece']}拉出一条连续的线条"
        if "onepiece" in labels
        else f"用{labels['top']}和{labels['bottom']}分清上下身比例"
    )
    return f"{framing}{center}，最后用{labels['shoes']}收住下半身。"


def recommendation_block(
    v: Views,
    intent: RecommendationIntent,
    *,
    title: str,
    text: str,
    items: list[dict],
    brand_ids: list[str],
    generated_by: Literal["rules", "llm"],
    basis_note: str,
) -> dict:
    return {
        "type": "recommendation",
        "basis": intent.basis,
        "title": title,
        "text": text,
        "items": [
            {"key": f"item-{index}", **item} for index, item in enumerate(items, 1)
        ],
        "brands": [ref for key in brand_ids if (ref := v.s.ref(key))],
        "note": f"推荐 · 未核实。{basis_note}",
        "generated_by": generated_by,
        "citation_ids": [],
    }


def rules_recommendation(
    v: Views,
    intent: RecommendationIntent,
    catalog_items: list[Item],
    brand_list: dict | None,
    *,
    used_scene_wear: bool,
) -> dict | None:
    styles = person_styles(v, intent.person_id)
    style = intent.style or (styles[0] if styles else None)
    scene = intent.scene
    if not used_scene_wear and (scene or style) and not intent.target["category"]:
        _, catalog_items = scene_wear(
            scene or "weekend",
            intent.month,
            intent.style_weights,
            style=style,
            menswear=intent.gender == "men",
            formal=intent.formal,
        )
    items = [
        {
            "category": item.category,
            "label": item.name,
            "color": item.color.name,
            "material": None,
        }
        for item in catalog_items
    ]
    category = intent.target["category"]
    if not items and category:
        target = intent.target
        label = (
            f"{target['color'] or ''}{target['material'] or ''}"
            f"{shape_label(category, target['subcategory'] or 'other')}"
        )
        items = [
            {
                "category": category,
                "label": label,
                "color": target["color"],
                "material": target["material"],
            }
        ]
    if not items:
        return None
    brand_ids = recommendation_brands(v, intent, styles, brand_list=brand_list)[:4]
    title = " · ".join(
        filter(
            None,
            (
                "宴会" if intent.formal else SCENES[scene][0] if scene else None,
                STYLE_NAMES[style] if style else None,
                "搭配建议" if catalog_items else "选款建议",
            ),
        )
    )
    text = (
        outfit_reason(catalog_items)
        if catalog_items
        else f"先确定{items[0]['label']}的版型，试穿时留出活动余量。"
    )
    basis_note = "依据基础单品库和场景规则" if catalog_items else "依据所问品类"
    if styles and not intent.style:
        basis_note += "，参考近期有来源造型的风格标签"
    if brand_ids:
        basis_note += "，品牌按库内编辑资料筛选" if brand_list else "，品牌参考风格向量"
    return recommendation_block(
        v,
        intent,
        title=title,
        text=text,
        items=items[:6],
        brand_ids=brand_ids,
        generated_by="rules",
        basis_note=basis_note + "。",
    )


def recommend_brands(
    views: Views,
    *,
    style: str | None = None,
    scene: str | None = None,
    budget: int | None = None,
    category: str | None = None,
    subcategory: str | None = None,
    gender: str | None = None,
    preferred: list[str] | None = None,
    formal: bool = False,
) -> dict | None:
    if budget is not None and category:
        basis = "budget"
        label = requested_item_label(category, subcategory)
        title = f"{budget} 元内 · {label}"
        note = (
            "入选与排序为编辑分析，按品牌强项品类及全线编辑价格带筛选，"
            "优先推荐价带在预算内或上限接近预算的品牌，"
            "具体单品价格需另查。"
        )
    elif style:
        basis = "style"
        title = f"{STYLE_NAMES[style]} · 编辑选的品牌"
        note = "入选与排序为编辑分析，依据品牌风格向量，兼顾不同价位档。"
        if preferred:
            note = "入选与排序为编辑分析，优先参考话题关联品牌，再看品牌风格向量。"
    elif scene:
        basis = "scene"
        title = f"{'宴会' if formal else SCENES[scene][0]} · 编辑选的品牌"
        note = (
            "入选与排序为编辑分析，依据正式场合的风格向量和品牌场景标签。"
            if formal
            else "入选与排序为编辑分析，依据品牌场景标签，兼顾不同价位档。"
        )
        if budget is not None:
            title = f"{budget} 元内 · {title}"
            note += "价格带覆盖品牌全线，具体单品价格需另查。"
    else:
        return None

    ranked = []
    for key in views.s.of("brand"):
        data = views.s.records[key]
        if data["status"] == "paused" or (
            gender and data["gender_focus"] not in {gender, "unisex"}
        ):
            continue
        brand = views.brand(key)
        refs = citation_ids(views.s.fact(key, "/identity"))
        if not refs or brand["tier"] is None:
            continue
        band = brand["price_band_cny"]
        if budget is not None and (not band or band["min_minor"] > budget * 100):
            continue
        score, covered = None, brand["categories"]
        if basis == "budget":
            signatures = [
                i for i in signature_items(views, brand) if i["category"] == category
            ]
            if not signatures:
                continue
            covered = [category]
            shape_match = any(i["subcategory"] == subcategory for i in signatures)
            cap = budget * 100
            difference = band["max_minor"] - cap
            # An outerwear label without a recorded coat signature is a weaker lead at equal cost.
            gap = abs(difference) + (cap // 5 if subcategory and not shape_match else 0)
            order = (difference > 0, brand["tier"], gap, not shape_match, key)
        elif basis == "style":
            weight = data["style_vec"].get(style, 0)
            linked = key in (preferred or ())
            if not (weight or linked):
                continue
            score = weight if not linked else None
            order = (not linked, -weight, key)
        else:
            if scene not in brand["scene_tags"]:
                continue
            if formal:
                score = formal_brand_score(data["style_vec"])
                if score <= 0:
                    continue
            order = (-(score or 0), key)
        ranked.append(
            (
                order,
                {
                    "brand": brand,
                    "score": score,
                    "basis": "vector" if score is not None else "editorial_override",
                    "covered_categories": covered,
                    "citation_ids": refs,
                },
            )
        )

    rows = [row for _, row in sorted(ranked, key=lambda pair: pair[0])]
    if len(rows) < 3:
        return None
    if basis != "budget":
        linked = [row for row in rows if row["brand"]["id"] in (preferred or ())]
        by_tier = {row["brand"]["tier"]: row for row in linked}
        for row in rows:
            by_tier.setdefault(row["brand"]["tier"], row)
        first = linked + [row for row in by_tier.values() if row not in linked]
        rows = first + [row for row in rows if row not in first]
    brands = rows[:6]
    if basis != "budget":
        brands.sort(key=lambda row: -row["brand"]["tier"])
    return {
        "type": "brand_list",
        "basis": basis,
        "title": title,
        "style": style,
        "scene": scene,
        "category": category,
        "budget_cny": budget,
        "brands": brands,
        "note": note,
        "citation_ids": unique([cid for row in brands for cid in row["citation_ids"]]),
    }


# Sourced blocks come first; the unverified recommendation sits after them and before the
# wear-it tips, so it never pushes a sourced look down or trails the follow-up chips.
TRAILING_BLOCKS = {"wear_it", "trend_context", "follow_ups", "citations"}


def insert_recommendation(blocks: list[dict], block: dict) -> None:
    blocks[:] = [row for row in blocks if row["type"] != "recommendation"]
    position = next(
        (i for i, row in enumerate(blocks) if row["type"] in TRAILING_BLOCKS), len(blocks)
    )
    blocks.insert(position, block)
