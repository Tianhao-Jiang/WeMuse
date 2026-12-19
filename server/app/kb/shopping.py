"""Generate search terms from confirmed features. Never supply a product from memory."""

from typing import Annotated, Self

from pydantic import Field, model_validator

from app.catalog import SHAPES
from app.kb.images import DETAILS as VISIBLE_DETAILS
from app.kb.images import TEXTURES
from app.kb.schemas import Key, Short, StrictModel
from app.kb.taxonomy import CATEGORY_NAMES, SHAPE_NAMES, Category

EXTRA = {
    "outer": {"jacket": "夹克", "coat": "大衣", "vest": "马甲", "shell": "冲锋衣"},
    "top": {"sweatshirt": "圆领卫衣", "tank": "背心"},
    "bottom": {"skirt": "半身裙", "jeans": "牛仔裤", "trousers": "长裤"},
    "onepiece": {k: SHAPE_NAMES[k] for k in ("mini_dress", "midi_dress", "maxi_dress")},
    "shoes": {"sandals": "凉鞋", "ballet_flats": "芭蕾鞋"},
    "bag": {
        "shoulder_bag": "单肩包",
        "crossbody_bag": "斜挎包",
        "tote_bag": "托特包",
        "backpack": "双肩包",
        "handbag": "手提包",
        "bucket_bag": "水桶包",
        "hobo_bag": "月牙包",
    },
    "accessory": {
        "cap": "棒球帽",
        "hat": "帽子",
        "watch": "腕表",
        "jewelry": "首饰",
        "beanie": "针织帽",
        "scarf": "围巾",
        "belt": "腰带",
        "sunglasses": "墨镜",
        "necklace": "项链",
        "earrings": "耳饰",
    },
}
LABELS = SHAPE_NAMES | {"tee": "T恤", "blazer": "西装外套", "polo": "Polo衫"}
SHAPE_OPTIONS = {
    category: {
        **{shape: LABELS[shape] for shape in SHAPES.get(category, ())},
        **extra,
        "other": CATEGORY_NAMES[category],
    }
    for category, extra in EXTRA.items()
}
COLORS = [
    "黑色",
    "白色",
    "灰色",
    "米色",
    "卡其色",
    "棕色",
    "蓝色",
    "藏蓝色",
    "浅蓝色",
    "红色",
    "酒红色",
    "粉色",
    "绿色",
    "紫色",
    "黄色",
    "橙色",
    "银色",
    "金色",
]
DETAILS = [
    "宽松",
    "修身",
    "直筒",
    "短款",
    "长款",
    "落肩",
    "收腰",
    "高腰",
    "低腰",
    "A字",
    "廓形",
    "圆领",
    "V领",
    "翻领",
    "立领",
    "高领",
    "连帽",
    "长袖",
    "短袖",
    "无袖",
    "拉链",
    "双排扣",
    "单排扣",
    "口袋",
    "绑带",
    "垫肩",
    "开衩",
    "抽绳",
    "纯色",
    "条纹",
    "格纹",
    "印花",
    "刺绣",
    "拼色",
    "水洗",
    "做旧",
    "破洞",
    "牛仔",
    "针织",
    "罗纹",
    "皮质",
    "麂皮",
    "灯芯绒",
    "天鹅绒",
    "蕾丝",
    "缎面",
    "羊毛",
    "棉麻",
    "绗缝",
    "毛绒",
]
DETAILS = list(dict.fromkeys([*DETAILS, *VISIBLE_DETAILS, *TEXTURES]))


class Features(StrictModel):
    category: Category
    subcategory: Key
    color: Short | None
    details: Annotated[list[Short], Field(max_length=5)]

    @model_validator(mode="after")
    def check_options(self) -> Self:
        if self.subcategory not in SHAPE_OPTIONS[self.category]:
            raise ValueError("unknown shape")
        if self.color is not None and self.color not in COLORS:
            raise ValueError("unknown color")
        if len(set(self.details)) != len(self.details) or set(self.details).difference(DETAILS):
            raise ValueError("unknown or duplicate details")
        if len({"长袖", "短袖", "无袖"}.intersection(self.details)) > 1:
            raise ValueError("inconsistent sleeves")
        return self

    @property
    def label(self) -> str:
        return SHAPE_OPTIONS[self.category][self.subcategory]


class SearchRequest(Features):
    observation_id: Key
    version: Annotated[int, Field(ge=1)]
    budget_cny: Annotated[int, Field(ge=1, le=100000)] | None

    use_brand: bool = False


def search_terms(body: SearchRequest, hint: str | None = None) -> list[dict[str, str]]:
    brand = [hint] if hint and body.use_brand else []
    broad = [body.color] if body.color else []
    extra = [detail for detail in body.details if detail not in body.label]
    queries = [{"kind": "precise", "text": " ".join([*brand, *broad, *extra, body.label])}]
    simple = BASE_SHAPE.get(body.subcategory, body.subcategory)
    if brand or extra or simple != body.subcategory:
        queries.append(
            {"kind": "broad", "text": " ".join([*broad, SHAPE_OPTIONS[body.category][simple]])}
        )
    return queries


BASE_SHAPE = {
    "coat_long": "coat",
    "straight_jeans": "jeans",
    "chunky_sneakers": "sneakers",
    "pleated_skirt": "skirt",
    "mini_skirt": "skirt",
    "slip_skirt": "skirt",
    "slim_trousers": "trousers",
    "wide_trousers": "trousers",
    "turtleneck": "knit_sweater",
}
