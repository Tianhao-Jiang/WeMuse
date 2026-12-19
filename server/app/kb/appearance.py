import re

from app.catalog import SHAPES
from app.engine.nl import SLOT_ALIASES
from app.kb.taxonomy import (
    CATEGORY_NAMES,
    COLOR_ALIASES,
    COLOR_HEX,
    SHAPE_NAMES,
    WEIGHT,
    normalize,
    shape_label,
)

SHAPES_IN_QUERY = (
    {name: (category, None) for category, name in CATEGORY_NAMES.items()}
    | {
        alias: (category, None)
        for category, names in SLOT_ALIASES.items()
        for alias in names
    }
    | {
        SHAPE_NAMES[shape]: (category, shape)
        for category, shapes in SHAPES.items()
        for shape in shapes
    }
    | {
        "大衣": ("outer", "coat_long"),
        "夹克": ("outer", None),
        "外套": ("outer", None),
        "靴": ("shoes", None),
        "长靴": ("shoes", "tall_boots"),
        "连衣裙": ("onepiece", None),
        "短连衣裙": ("onepiece", "mini_dress"),
        "中长连衣裙": ("onepiece", "midi_dress"),
        "长连衣裙": ("onepiece", "maxi_dress"),
        "礼服": ("onepiece", None),
        "褶裙": ("bottom", "pleated_skirt"),
        "半裙": ("bottom", None),
        "裙": ("onepiece", None),
        "上衣": ("top", None),
        "裤": ("bottom", None),
        "包": ("bag", None),
        "鞋": ("shoes", None),
        "配饰": ("accessory", None),
    }
)
MATERIALS = {
    "丝绒": ("丝绒", "天鹅绒"),
    "羊绒": ("羊绒",),
    "羊毛": ("羊毛",),
    "皮革": ("皮革", "皮质", "真皮", "皮衣"),
    "皮草": ("皮草",),
    "针织": ("针织",),
    "亚麻": ("亚麻",),
    "牛仔": ("牛仔", "丹宁"),
    "缎面": ("缎面", "丝缎"),
    "蕾丝": ("蕾丝",),
}
TOPIC_MATERIALS = MATERIALS | {
    "皮草": (
        "皮草",
        "羊羔",
        "剪羊毛",
        "毛绒",
        "人造毛",
        "仿毛",
        "裘皮",
        "fur",
        "shearling",
    ),
    "灯芯绒": ("灯芯绒", "corduroy"),
    "尼龙": ("尼龙", "锦纶", "nylon"),
    "提花": ("提花", "jacquard"),
    "帆布": ("帆布", "canvas"),
    "羽绒": ("羽绒",),
    "羊绒": ("羊绒", "cashmere"),
    "牛仔": ("牛仔", "丹宁", "denim"),
}
TOPIC_ITEM_WORDS = {**SHAPE_NAMES, "coat_long": "大衣"}
TOPIC_ITEM_DETAILS = ("冲锋衣", "芭蕾鞋")
LOOK_TERMS = {"圣诞": ("圣诞", "santa", "christmas"), "露肩": ("露肩", "一字肩")}
COLORS = {name: name for name in COLOR_HEX} | {
    alias: name for alias, name in COLOR_ALIASES.items() if not alias.isascii()
}
SHAPE_PATTERN = re.compile("|".join(sorted(SHAPES_IN_QUERY, key=len, reverse=True)))
COLOR_PATTERN = re.compile("|".join(sorted(COLORS, key=len, reverse=True)))


def requested_item_label(category: str, subcategory: str | None) -> str:
    return TOPIC_ITEM_WORDS.get(subcategory) or shape_label(category, subcategory or "other")


def topic_materials(text: str) -> set[str]:
    words = normalize(text)
    return {
        material
        for material, aliases in TOPIC_MATERIALS.items()
        if any(
            re.search(rf"(?<![a-z0-9]){alias}(?![a-z0-9])", words)
            if alias.isascii()
            else alias in words
            for alias in aliases
        )
    }


def matches_topic_item(topic: dict, item: dict) -> bool:
    details = item["details"]
    material = item["material"] or ""
    observed = topic_materials(" ".join([material, *details]))
    # 毛边 alone describes trim and does not identify a fur garment.
    if "毛" in (material, *details):
        observed.add("皮草")
    name = topic["name"]
    named_materials = topic_materials(name)
    if observed & named_materials:
        return True
    shape = item["subcategory"]
    if any(
        item["category"] == key["category"]
        and shape == key["subcategory"]
        and observed.intersection(topic_materials(key["label"]))
        for key in topic["key_items"]
    ):
        return True
    if topic["topic_kind"] == "material" and named_materials:
        return False
    return any(
        word in name
        and (
            word == TOPIC_ITEM_WORDS.get(shape)
            or any(word in detail for detail in details)
        )
        for word in (*TOPIC_ITEM_WORDS.values(), *TOPIC_ITEM_DETAILS)
    )


def appearance(query: str) -> dict:
    shape = SHAPE_PATTERN.search(query)
    category, subcategory = SHAPES_IN_QUERY[shape.group()] if shape else (None, None)
    before_shape = query[: shape.start()].rstrip() if shape else ""
    color_prefix = re.split(r"[，。！？?！、,]", before_shape)[-1]
    color_prefix = re.split(r"穿[了的着]|搭[配的]|[套件条双]", color_prefix)[-1]
    material = next(
        (
            key
            for key, aliases in MATERIALS.items()
            if any(word in query for word in aliases)
        ),
        None,
    )
    color = None
    if explicit := re.search(rf"({COLOR_PATTERN.pattern})色", color_prefix or query):
        color = COLORS[explicit[1]]
    elif shape:
        adjectives = color_prefix
        for aliases in MATERIALS.values():
            for word in aliases:
                adjectives = adjectives.replace(word, "")
        for aliases in LOOK_TERMS.values():
            for word in aliases:
                adjectives = adjectives.replace(word, "")
        if bare := re.search(rf"({COLOR_PATTERN.pattern})\s*$", adjectives):
            color = COLORS[bare[1]]
    return {
        "category": category,
        "subcategory": subcategory,
        "color": color,
        "material": material,
        "silhouette": None,
        "terms": [
            key
            for key, aliases in LOOK_TERMS.items()
            if any(word in query.lower() for word in aliases)
        ],
    }


def item_score(target: dict, item: dict, title: str) -> int:
    for field in ("category", "subcategory", "color", "material"):
        if not (expected := target[field]):
            continue
        actual = item[field] or ""
        if field == "color":
            actual = actual.removesuffix("色")
            actual = COLOR_ALIASES.get(actual, actual)
            if actual == expected or (len(expected) == 1 and actual.endswith(expected)):
                continue
        elif field == "material":
            if any(alias in actual for alias in MATERIALS[expected]):
                continue
        elif expected == actual:
            continue
        return 0
    details = normalize(" ".join([item.get("product_name") or "", *item["details"]]))
    if any(
        not any(
            word in details or (term == "圣诞" and word in normalize(title))
            for word in LOOK_TERMS[term]
        )
        for term in target["terms"]
    ):
        return 0
    return (
        sum(
            bool(target[field])
            for field in ("category", "subcategory", "color", "material")
        )
        + len(target["terms"])
        + int(
            bool(
                target["color"]
                and item["color"]
                and item["color"].removesuffix("色") == target["color"]
            )
        )
    )


def anchor_item(items: list[dict]) -> dict:
    return max(
        items,
        key=lambda item: (
            WEIGHT[item["category"]],
            sum(
                bool(item[field])
                for field in ("color", "material", "silhouette", "details")
            ),
        ),
    )
