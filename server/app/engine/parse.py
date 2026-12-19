from collections.abc import Iterable
from colorsys import rgb_to_hsv
from dataclasses import dataclass, field
from functools import cached_property
from io import BytesIO

from PIL import Image, ImageOps

from app.catalog import BY_SLOT, ITEMS, REFERENCE_ROWS, REFERENCES, STYLES
from app.engine.memory import (
    FORMALITY_UP,
    WARMTH_UP,
    affects_recommendation,
    explore_styles,
)
from app.errors import AppError
from app.models import (
    Category,
    DetectedItem,
    GenerateRequest,
    Item,
    LookContext,
    Memory,
    ParsedReference,
    ReferenceAttribute,
    ReferenceColor,
    ReferenceSource,
    StyleCard,
    StyleKey,
    StyleMix,
    Weather,
)

DEMO_WEATHER = Weather(city="Beijing", temp_c=2, condition="sunny", label="晴 2°C")
IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_IMAGE_BYTES = 8 * 1024 * 1024


@dataclass(frozen=True)
class Brief:
    context: LookContext
    mix: StyleMix
    locked: tuple[Item, ...] = ()
    rejected: frozenset[str] = frozenset()
    memories: tuple[Memory, ...] = ()
    seed: int = 0
    reference: ParsedReference | None = None
    user_mix: StyleMix | None = None
    base_mix: StyleMix | None = None
    minimum_formality: float = 0.0
    minimum_warmth: int | None = None
    item_priorities: dict[str, float] = field(default_factory=dict)

    @property
    def primary_style(self) -> StyleKey:
        mix = self.user_mix or self.mix
        return max(mix, key=mix.__getitem__)

    @cached_property
    def warmth_boost(self) -> bool:
        return self.has_adjustment(WARMTH_UP)

    @property
    def item_warmth_boost(self) -> bool:
        return self.warmth_boost and self.minimum_warmth is None

    @cached_property
    def formality_boost(self) -> bool:
        return self.has_adjustment(FORMALITY_UP)

    def has_adjustment(self, value: str) -> bool:
        return any(
            memory.scope != "explore"
            and memory.constraint.kind == "other"
            and memory.constraint.value == value
            for memory in self.memories
        )

    def stream_data(self) -> dict:
        return {
            "scene": self.context.scene,
            "weather": (
                self.context.weather.model_dump(mode="json")
                if self.context.weather
                else None
            ),
            "style_mix": self.mix,
            "locked_item_ids": [item.id for item in self.locked],
            "reject_item_ids": sorted(self.rejected),
            "palette": self.reference.palette if self.reference else [],
            "reference": self.reference.model_dump(mode="json")
            if self.reference
            else None,
        }


def normalized(mix: StyleMix) -> StyleMix:
    total = sum(mix.values())
    if not total:
        return dict.fromkeys(STYLES, 1 / len(STYLES))
    return {key: mix[key] / total for key in STYLES if mix.get(key, 0) > 0}


def blend(a: StyleMix, b: StyleMix, a_share: float) -> StyleMix:
    a, b = normalized(a), normalized(b)
    return normalized(
        {
            key: a_share * a.get(key, 0.0) + (1 - a_share) * b.get(key, 0.0)
            for key in STYLES
        }
    )


def brief_for(
    request: GenerateRequest,
    memories: tuple[Memory, ...],
    card: StyleCard | None = None,
) -> Brief:
    source = request.source
    if source.reference_id and source.reference_id not in REFERENCES:
        raise AppError(404, "not_found", "没有找到这张参考图。")
    reference = source.parsed or (
        preset_reference(source.reference_id) if source.reference_id else None
    )
    supplied_mix = request.style_mix
    if reference:
        mix = (
            blend(supplied_mix, reference.style_mix, 0.75)
            if any(supplied_mix.values())
            else reference.style_mix
        )
    else:
        mix = supplied_mix or (
            card.mix if card and source.type in {"today", "muse"} else {}
        )
    memories = tuple(memory for memory in memories if affects_recommendation(memory))
    base_mix = normalized(mix)
    exploration_mix = dict.fromkeys(explore_styles(memories), 1.0)
    locked = []
    for item_id in dict.fromkeys(request.locked_item_ids):
        if item_id not in ITEMS:
            raise AppError(404, "not_found", "目录中没有找到锁定的单品。")
        locked.append(ITEMS[item_id])
    slots = [item.category for item in locked]
    if len(set(slots)) != len(slots) or (
        "onepiece" in slots and {"top", "bottom"} & set(slots)
    ):
        raise AppError(
            409, "locked_conflict", "锁定位置有重叠。连衣裙会同时占用上装和下装。"
        )
    scene = source.scene
    weather = request.weather
    if source.type == "today":
        scene = scene or "commute"
        weather = weather or DEMO_WEATHER
    return Brief(
        context=LookContext(scene=scene, weather=weather),
        mix=blend(base_mix, exploration_mix, 0.75) if exploration_mix else base_mix,
        locked=tuple(locked),
        rejected=frozenset(request.reject_item_ids),
        memories=memories,
        seed=request.seed,
        reference=reference,
        user_mix=normalized(supplied_mix) if any(supplied_mix.values()) else None,
        base_mix=base_mix,
    )


def detected(item: Item, hex_value: str | None = None) -> DetectedItem:
    color = (
        ReferenceColor(name=color_name(hex_value), hex=hex_value)
        if hex_value
        else ReferenceColor(name=item.color.name, hex=item.color.hex)
    )
    attributes = [
        ReferenceAttribute(
            attribute=key, value=property_.value, evidence="image_inferred"
        )
        for key in ("weave", "sheen", "weight", "drape", "structure")
        if (property_ := getattr(item.materials, key)).value is not None
    ]
    return DetectedItem(
        category=item.category,
        shape=item.render.shape,
        color=color,
        attributes=attributes,
    )


def preset_reference(reference_id: str) -> ParsedReference:
    reference = REFERENCES.get(reference_id)
    if reference is None:
        raise AppError(404, "not_found", "没有找到这张参考图。")
    return ParsedReference(
        palette=reference.palette,
        style_mix=reference.style_mix,
        detected_items=[
            detected(ITEMS[item_id])
            for item_id in REFERENCE_ROWS[reference.id]["detected_item_ids"]
        ],
        questions=[],
        source=ReferenceSource(type="preset", reference_id=reference.id),
    )


def hex_color(rgb: Iterable[int]) -> str:
    return "#" + "".join(f"{channel:02X}" for channel in rgb)


def hsv(hex_value: str) -> tuple[float, float, float]:
    return rgb_to_hsv(*(channel / 255 for channel in bytes.fromhex(hex_value[1:])))


def color_name(hex_value: str) -> str:
    hue, saturation, value = hsv(hex_value)
    if value < 0.20:
        return "墨黑"
    if saturation < 0.12:
        return "瓷白" if value > 0.86 else "烟灰" if value > 0.48 else "炭灰"
    if hue < 0.045 or hue >= 0.95:
        return "酒红" if value < 0.54 else "玫瑰红"
    if hue < 0.18:
        return "烟驼" if value < 0.70 else "燕麦"
    if hue < 0.48:
        return "苔绿" if value < 0.62 else "鼠尾草绿"
    if hue < 0.76:
        return "藏青" if value < 0.42 else "雾蓝"
    return "灰紫"


def quantized_palette(image: Image.Image) -> list[str]:
    quantized = image.quantize(colors=5, method=Image.Quantize.MEDIANCUT)
    counts = sorted(quantized.getcolors() or [], key=lambda pair: (-pair[0], pair[1]))
    table = quantized.getpalette()
    palette = [hex_color(table[index * 3 : index * 3 + 3]) for _, index in counts]
    return (palette * 5)[:5]


def region_color(image: Image.Image, y: float, y_end: float) -> str:
    width, height = image.size
    region = image.crop(
        (
            width // 4,
            int(height * y),
            max(width // 4 + 1, (3 * width) // 4),
            max(int(height * y) + 1, int(height * y_end)),
        )
    )
    return quantized_palette(region)[0]


def styles_from_palette(palette: list[str]) -> StyleMix:
    colors = [hsv(hex_value) for hex_value in palette]
    low_sat = sum(s < 0.22 for _, s, _ in colors) / len(colors)
    strong = sum(s >= 0.43 for _, s, _ in colors) / len(colors)
    earth = sum(0.06 <= h < 0.43 and s >= 0.15 for h, s, _ in colors) / len(colors)
    cool = sum(0.48 <= h < 0.76 and s >= 0.16 for h, s, _ in colors) / len(colors)
    contrast = max(v for _, _, v in colors) - min(v for _, _, v in colors)
    scores: StyleMix = {
        "urban_minimal": 0.22 + 0.53 * low_sat,
        "quiet_luxury": 0.19 + 0.30 * low_sat + 0.20 * earth,
        "avant_romantic": 0.12 + 0.44 * strong + 0.20 * contrast,
        "utility": 0.12 + 0.54 * earth,
        "retro": 0.13 + 0.28 * earth + 0.17 * strong,
        "street": 0.11 + 0.23 * strong + 0.28 * contrast,
        "athleisure": 0.13 + 0.44 * cool,
        "preppy": 0.14 + 0.18 * cool + 0.12 * contrast,
    }
    return normalized(dict(sorted(scores.items(), key=lambda pair: -pair[1])[:4]))


def decode_image(raw: bytes, *, max_side: int) -> Image.Image:
    try:
        with Image.open(BytesIO(raw), formats=sorted(IMAGE_FORMATS)) as source:
            if source.width * source.height > 24_000_000:
                raise AppError(413, "image_too_large", "图片像素过多，请缩小后再上传。")
            source.verify()
        with Image.open(BytesIO(raw), formats=sorted(IMAGE_FORMATS)) as source:
            image = ImageOps.exif_transpose(source)
            image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
            rgb = image.convert("RGB")
            if "A" in image.getbands() or "transparency" in image.info:
                alpha = image.convert("RGBA").getchannel("A")
                rgb = Image.new("RGB", image.size, "#F3F0EA")
                rgb.paste(image.convert("RGB"), mask=alpha)
    except Image.DecompressionBombError as exc:
        raise AppError(
            413, "image_too_large", "图片像素过多，请缩小后再上传。"
        ) from exc
    except (OSError, SyntaxError, ValueError) as exc:
        raise AppError(
            415, "invalid_image", "请上传能打开的 JPG、PNG 或 WebP 图片。"
        ) from exc
    rgb.info.clear()
    return rgb


def image_reference(raw: bytes) -> ParsedReference:
    rgb = decode_image(raw, max_side=256)
    palette = quantized_palette(rgb)
    mix = styles_from_palette(palette)
    style = max(mix, key=mix.__getitem__)
    regions: list[tuple[Category, float, float]] = [
        ("top", 0.21, 0.47),
        ("bottom", 0.48, 0.78),
        ("shoes", 0.80, 0.97),
    ]
    if rgb.height >= rgb.width * 1.15:
        regions.insert(0, ("outer", 0.17, 0.42))
    items = []
    for category, start, end in regions:
        color = region_color(rgb, start, end)
        region_hsv = hsv(color)
        item = max(
            BY_SLOT[category],
            key=lambda candidate: (
                candidate.styles.get(style, 0)
                - 0.30
                * sum(abs(a - b) for a, b in zip(hsv(candidate.color.hex), region_hsv))
            ),
        )
        items.append(detected(item, color))
    questions = []
    if len(set(palette)) <= 2 or rgb.height <= rgb.width:
        questions.append("画面里最想保留的是哪件单品？")
    return ParsedReference(
        palette=palette,
        style_mix=mix,
        detected_items=items,
        questions=questions,
        source=ReferenceSource(type="upload", reference_id=None),
    )
