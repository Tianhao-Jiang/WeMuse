import re
import unicodedata
from typing import Literal

from app.catalog import SHAPE_LABELS, SHAPES, SLOT_LABELS
from app.engine.nl import SCENE_ALIASES

StyleAxis = Literal[
    "quiet_luxury",
    "old_money",
    "minimal",
    "clean_fit",
    "french_chic",
    "korean_casual",
    "preppy",
    "office_siren",
    "balletcore",
    "sweet_cool",
    "y2k",
    "avant_garde",
    "grunge_rock",
    "streetwear",
    "workwear",
    "gorpcore",
    "techwear",
    "athleisure",
    "new_chinese",
    "retro_glam",
    "dopamine",
    "boho_chic",
    "stage_party",
    "classic_luxury",
]
SceneKey = Literal[
    "commute",
    "date",
    "concert",
    "interview",
    "weekend",
    "travel",
    "party",
    "campus",
    "airport",
    "stage",
    "runway",
    "outdoor",
    "sport",
    "photo_shoot",
    "other",
]
Category = Literal["outer", "top", "bottom", "onepiece", "shoes", "bag", "accessory"]
EvidenceGrade = Literal["verified", "reported", "community", "unverified"]
EntityKind = Literal["brand", "person", "group", "event", "look", "topic"]
GRADES = {"unverified": 0, "community": 1, "reported": 2, "verified": 3}
GRADE_LABELS = {"verified": "有出处", "reported": "媒体报道"}
GRADE_WEIGHT = {
    "unverified": 0.30,
    "community": 0.55,
    "reported": 0.85,
    "verified": 1.0,
}
SHAPE_NAMES = SHAPE_LABELS | {
    "pleated_skirt": "百褶裙",
    "mini_dress": "短连衣裙",
    "midi_dress": "中长连衣裙",
    "maxi_dress": "长连衣裙",
}
FORMAL_STYLE_WEIGHTS = {"classic_luxury": 0.45, "retro_glam": 0.30, "quiet_luxury": 0.25}
CATEGORY_NAMES = SLOT_LABELS | {"bag": "包", "accessory": "配饰"}
STYLE_NAMES = {
    "quiet_luxury": "静奢",
    "old_money": "老钱风",
    "minimal": "极简",
    "clean_fit": "Clean Fit",
    "french_chic": "法式慵懒",
    "korean_casual": "韩系",
    "preppy": "学院风",
    "office_siren": "智性职场",
    "balletcore": "芭蕾风",
    "sweet_cool": "甜酷",
    "y2k": "千禧 Y2K",
    "avant_garde": "先锋解构",
    "grunge_rock": "摇滚做旧",
    "streetwear": "街头潮牌",
    "workwear": "复古工装",
    "gorpcore": "轻户外",
    "techwear": "都市机能",
    "athleisure": "运动休闲",
    "new_chinese": "新中式",
    "retro_glam": "复古摩登",
    "dopamine": "多巴胺",
    "boho_chic": "波西米亚",
    "stage_party": "舞台感",
    "classic_luxury": "经典贵气",
}
SCENES = SCENE_ALIASES | {
    "airport": ("机场", "航站楼"),
    "stage": ("舞台",),
    "runway": ("秀场",),
    "outdoor": ("户外", "爬山", "徒步", "露营"),
    "sport": ("运动", "健身", "跑步", "瑜伽"),
    "photo_shoot": ("出片", "拍照", "写真", "毕业照"),
    "other": ("其他",),
}
WEIGHT = {
    "onepiece": 0.55,
    "outer": 0.45,
    "top": 0.30,
    "bottom": 0.30,
    "shoes": 0.12,
    "bag": 0.08,
    "accessory": 0.08,
}
COLOR_HEX = {
    "黑": "#222222",
    "白": "#FAFAFA",
    "米白": "#EEEAE5",
    "奶白": "#F6EFE0",
    "灰": "#808080",
    "深灰": "#4A4B4E",
    "浅灰": "#B7B9BD",
    "炭灰": "#393B3E",
    "红": "#AB272E",
    "正红": "#C72632",
    "酒红": "#762C3E",
    "深红": "#812532",
    "粉": "#DB8C9E",
    "浅粉": "#F2BCC8",
    "玫红": "#C73574",
    "蓝": "#416898",
    "浅蓝": "#9AB8D3",
    "深蓝": "#223552",
    "藏蓝": "#222D48",
    "牛仔蓝": "#507397",
    "钴蓝": "#254BFF",
    "海军蓝": "#222D48",
    "绿": "#53765A",
    "橄榄绿": "#6E7253",
    "军绿": "#5A6347",
    "墨绿": "#304E42",
    "浅绿": "#B3C69F",
    "紫": "#806191",
    "淡紫": "#BBA9CC",
    "橙": "#D78A48",
    "黄": "#DCB456",
    "柠檬黄": "#EAD44E",
    "米": "#DCCDB2",
    "卡其": "#9B876C",
    "驼": "#AC8763",
    "棕": "#805B45",
    "咖啡": "#6B4938",
    "巧克力": "#54372D",
    "深棕": "#53382C",
    "浅棕": "#AE886A",
    "金": "#C6A460",
    "银": "#B5BAC4",
    "透明": None,
}
COLOR_ALIASES = {
    "墨黑": "黑",
    "纯黑": "黑",
    "瓷白": "白",
    "纯白": "白",
    "烟灰": "深灰",
    "燕麦": "米",
    "杏": "米",
    "烟驼": "驼",
    "咖": "咖啡",
    "褐": "棕",
    "藏青": "藏蓝",
    "深海军蓝": "藏蓝",
    "雾蓝": "浅蓝",
    "葡萄酒红": "酒红",
    "勃艮第红": "酒红",
    "牛血红": "酒红",
    "玫瑰红": "红",
    "玫瑰粉": "粉",
    "灰紫": "紫",
    "苔绿": "橄榄绿",
    "鼠尾草绿": "浅绿",
    "雾银": "银",
    "black": "黑",
    "white": "白",
    "ivory": "米白",
    "gray": "灰",
    "grey": "灰",
    "red": "红",
    "burgundy": "酒红",
    "pink": "粉",
    "blue": "蓝",
    "navy": "藏蓝",
    "green": "绿",
    "olive": "橄榄绿",
    "purple": "紫",
    "orange": "橙",
    "yellow": "黄",
    "beige": "米",
    "khaki": "卡其",
    "camel": "驼",
    "brown": "棕",
    "gold": "金",
    "silver": "银",
    "奶油白": "奶白",
    "象牙白": "米白",
    "米黄": "米",
}

HAN = r"[\u3400-\u9fff]"
LATIN_OR_NUMBER = r"[A-Za-zÀ-ÖØ-öø-ɏＡ-Ｚａ-ｚ\d]"
MIXED_BOUNDARY = re.compile(
    rf"(?<={HAN})(?={LATIN_OR_NUMBER})|(?<={LATIN_OR_NUMBER})(?={HAN})"
)


def space_mixed_text(value: str) -> str:
    return MIXED_BOUNDARY.sub(" ", value)


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold().replace("æ", "ae")
    return " ".join("".join(c if c.isalnum() else " " for c in value).split())


def color_hex(value: str | None) -> str | None:
    if not value:
        return None
    if re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        return value.upper()
    name = value.casefold().strip().removesuffix("色")
    return COLOR_HEX.get(COLOR_ALIASES.get(name, name))


def valid_shape(category: str, subcategory: str) -> bool:
    if subcategory == "other":
        return True
    if category in {"bag", "accessory"}:
        return bool(re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*", subcategory))
    if category == "onepiece" and subcategory in {
        "mini_dress",
        "midi_dress",
        "maxi_dress",
    }:
        return True
    return subcategory in SHAPES.get(category, ())


def shape_label(category: str, subcategory: str) -> str:
    return SHAPE_NAMES.get(subcategory, CATEGORY_NAMES[category])
