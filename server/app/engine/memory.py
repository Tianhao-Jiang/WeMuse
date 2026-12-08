import re
from datetime import datetime, time, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

from app.catalog import STYLE_LABELS
from app.models import Constraint, Item, Memory, Scope, StyleKey

SHANGHAI = ZoneInfo("Asia/Shanghai")
COLORS = {
    "黑": ("墨黑", "纯黑", "黑色", "黑"),
    "白": ("纯白", "白色", "白"),
    "奶油白": ("奶油白", "米白", "奶白"),
    "灰": ("炭灰", "烟灰", "灰色", "灰"),
    "米": ("燕麦", "米色", "杏色"),
    "驼": ("烟驼", "卡其", "驼色", "驼"),
    "棕": ("咖啡色", "咖色", "棕色", "褐色", "棕"),
    "藏青": ("深海军蓝", "海军蓝", "藏蓝", "藏青", "深蓝"),
    "蓝": ("蓝色", "蓝"),
    "钴蓝": ("钴蓝",),
    "酒红": ("葡萄酒红", "勃艮第红", "酒红", "牛血红"),
    "红": ("红色", "红"),
    "粉": ("玫瑰粉", "粉色", "粉"),
    "紫": ("灰紫", "紫色", "紫"),
    "苔绿": ("苔绿", "橄榄绿", "鼠尾草绿"),
    "绿": ("绿色", "绿"),
    "银": ("雾银", "银色", "银"),
    "浅色": ("浅色",),
    "深色": ("深色",),
}
MATERIALS = {
    "羊毛": ("羊毛", "美利奴"),
    "羊绒": ("羊绒",),
    "缎面": ("缎面", "缎料", "绸缎", "缎"),
    "皮革": ("皮革", "真皮", "牛皮", "皮质", "皮衣"),
    "麂皮": ("翻毛皮", "麂皮", "绒面"),
    "牛仔": ("丹宁", "牛仔"),
    "尼龙": ("锦纶", "尼龙"),
    "针织": ("针织",),
    "亚麻": ("亚麻",),
    "棉": ("纯棉", "棉质", "棉"),
    "薄纱": ("透纱", "薄纱"),
    "花呢": ("粗花呢", "花呢"),
    "灯芯绒": ("灯芯绒",),
}
SHAPE_ALIASES = {
    "slim_trousers": ("紧身裤", "贴身裤", "小脚裤", "修身裤", "窄脚裤", "紧身牛仔裤", "紧腿裤"),
    "wide_trousers": ("阔腿裤", "阔腿", "宽腿裤"),
    "straight_jeans": ("直筒牛仔裤", "直筒牛仔"),
    "cargo_pants": ("工装裤",),
    "shorts": ("短裤", "热裤"),
    "mini_skirt": ("超短裙", "短裙"),
    "pleated_skirt": ("百褶裙", "褶裙"),
    "slip_skirt": ("缎裙", "半身缎裙"),
    "skirts": ("半身裙", "裙子", "裙装"),
    "pumps": ("高跟鞋", "浅口鞋", "细高跟"),
    "loafers": ("乐福鞋", "便士鞋"),
    "sneakers": ("运动鞋", "跑鞋", "球鞋"),
    "tall_boots": ("长靴", "长筒靴"),
    "ankle_boots": ("短靴",),
    "boots": ("靴子", "靴"),
    "coat_long": ("长大衣", "长款大衣", "大衣"),
    "blazer": ("西装", "西服"),
    "puffer": ("羽绒服", "羽绒外套"),
    "cardigan": ("开衫",),
    "trench": ("风衣",),
    "denim_jacket": ("牛仔夹克",),
    "turtleneck": ("高领毛衣", "高领针织", "高领"),
    "hoodie": ("连帽衫", "卫衣"),
    "onepiece": ("连衣裙", "裙装"),
}
STYLE_ALIASES = {key: (label,) for key, label in STYLE_LABELS.items()} | {
    "urban_minimal": ("都市极简", "极简", "简约"),
    "avant_romantic": ("先锋浪漫", "先锋", "浪漫"),
    "utility": ("机能工装", "机能", "工装"),
    "athleisure": ("运动休闲", "运动风"),
}

TODAY = re.compile(r"今天|今日|今儿|今晚|今早|今晨|今夜")
LONG_TERM = re.compile(r"一直|从不|再也不|永远|以后|今后|从来不|通常不|平时|长期|一向")
EXPLORE = re.compile(r"想试|试试|想尝试|尝试一下|试穿|试一试")
NEGATIVE = re.compile(
    r"不想穿|不愿穿|不要|别(?:再)?(?:穿|用|选)?|不(?:再|爱|会|能|喜欢|穿|用|选)|避免|去掉|换掉|拒绝|讨厌|避开"
)
FORMALITY_UP = "formality:+1"
WARMTH_UP = "warmth:+1"
FIT_ADJUSTMENTS = {
    FORMALITY_UP: re.compile(r"见客户|更正式|正式一点|正式点|正式些"),
    WARMTH_UP: re.compile(r"更暖和|暖和一点|暖和点|暖一点|保暖一点"),
}


def current_time() -> datetime:
    return datetime.now(SHANGHAI)


def expiration(scope: Scope, now: datetime) -> str | None:
    if scope == "today":
        return datetime.combine(now.date() + timedelta(days=1), time(), SHANGHAI).isoformat()
    return None


def mention(text: str, aliases: dict[str, tuple[str, ...]]) -> str | None:
    hits = (
        (text.index(word), -len(word), key)
        for key, variants in aliases.items()
        for word in variants
        if word in text
    )
    return min(hits, default=(0, 0, None))[2]


def constraint_for(text: str) -> Constraint | None:
    negative = NEGATIVE.search(text)
    if negative:
        subject = text[negative.end() :]
        color = mention(subject, COLORS)
        material = mention(subject, MATERIALS)
        shape = mention(subject, SHAPE_ALIASES)
        if color:
            return Constraint(kind="avoid_color", value=color)
        specific_material = re.search(
            r"牛仔(?!裤|夹克|外套)|材质|面料|皮革|羊毛|羊绒|太扎|过敏", subject
        )
        if shape and (not material or not specific_material):
            return Constraint(kind="avoid_shape", value=shape)
        if material:
            return Constraint(kind="avoid_material", value=material)
    else:
        for value, pattern in FIT_ADJUSTMENTS.items():
            if pattern.search(text):
                return Constraint(kind="other", value=value)
        style = mention(text, STYLE_ALIASES)
        if style:
            return Constraint(kind="prefer_style", value=style)
        color = mention(text, COLORS)
        if color:
            return Constraint(kind="prefer_color", value=color)
    return None


def make_memory(text: str, now: datetime) -> Memory:
    scoped_now = now.astimezone(SHANGHAI)
    scope: Scope = "today"
    if not TODAY.search(text):
        if LONG_TERM.search(text):
            scope = "long_term"
        elif EXPLORE.search(text):
            scope = "explore"
    return Memory(
        id=str(uuid4()),
        text=text,
        scope=scope,
        constraint=constraint_for(text) or Constraint(kind="other", value=text),
        expires_at=expiration(scope, scoped_now),
        created_at=scoped_now.isoformat(),
        active=True,
    )


def read_memory(payload: dict) -> Memory:
    memory = Memory.model_validate(payload)
    if memory.constraint.kind == "other" and memory.constraint.value == memory.text:
        constraint = constraint_for(memory.text)
        if constraint and constraint.kind == "other":
            return memory.model_copy(update={"constraint": constraint})
    return memory


def active_memories(memories: list[Memory], now: datetime) -> tuple[Memory, ...]:
    return tuple(
        memory
        for memory in memories
        if memory.active
        and (memory.expires_at is None or datetime.fromisoformat(memory.expires_at) > now)
    )


def affects_recommendation(memory: Memory) -> bool:
    kind, value = memory.constraint.kind, memory.constraint.value
    if kind == "prefer_style":
        return value in STYLE_LABELS
    if kind == "prefer_color":
        return True
    if memory.scope == "explore":
        return False
    return kind != "other" or value in FIT_ADJUSTMENTS


def explore_styles(memories: tuple[Memory, ...]) -> tuple[StyleKey, ...]:
    return tuple(
        style
        for style in STYLE_LABELS
        if any(
            memory.scope == "explore"
            and memory.constraint.kind == "prefer_style"
            and memory.constraint.value == style
            for memory in memories
        )
    )


def style_accent(items: tuple[Item, ...], style: StyleKey) -> Item | None:
    item = max(items, key=lambda item: item.styles.get(style, 0.0))
    return item if item.styles.get(style, 0.0) >= 0.5 else None


def color_matches(item: Item, value: str) -> bool:
    if value in {"浅色", "深色"}:
        rgb = bytes.fromhex(item.color.hex[1:])
        lightness = sum(channel * weight for channel, weight in zip(rgb, (0.2126, 0.7152, 0.0722)))
        return lightness >= 165 if value == "浅色" else lightness <= 90
    if value == "奶油白":
        return item.color.name == "奶油白"
    if value in {"藏青", "钴蓝", "酒红", "苔绿"}:
        return any(word in item.color.name for word in COLORS[value])
    return f"色:{value}" in item.tags or value in item.color.name


def shape_matches(item: Item, value: str) -> bool:
    if value == "skirts":
        return item.category == "onepiece" or item.render.shape.endswith("_skirt")
    if value == "boots":
        return item.render.shape in {"ankle_boots", "tall_boots"}
    if value == "sneakers":
        return item.render.shape in {"sneakers", "chunky_sneakers"}
    if value == "slim_trousers":
        return item.render.shape == value or (
            item.category == "bottom" and item.silhouette == "fitted"
        )
    if value == "onepiece":
        return item.category == "onepiece"
    return item.render.shape == value


def material_matches(item: Item, value: str) -> bool:
    if value == "麂皮":
        return item.render.texture == "suede"
    if value == "皮革":
        return item.render.texture in {"leather", "suede"}
    terms = " ".join((item.name, item.materials.composition.value or "", *item.tags))
    return any(alias in terms for alias in MATERIALS.get(value, (value,)))


def avoids(item: Item, constraint: Constraint) -> bool:
    matcher = {
        "avoid_color": color_matches,
        "avoid_material": material_matches,
        "avoid_shape": shape_matches,
    }.get(constraint.kind)
    return bool(matcher and matcher(item, constraint.value))


def preference(item: Item, memories: tuple[Memory, ...]) -> float:
    values = [
        item.styles.get(memory.constraint.value, 0.0)
        if memory.constraint.kind == "prefer_style"
        else float(color_matches(item, memory.constraint.value))
        for memory in memories
        if memory.constraint.kind in {"prefer_color", "prefer_style"}
    ]
    return sum(values) / len(values) if values else 0.5
