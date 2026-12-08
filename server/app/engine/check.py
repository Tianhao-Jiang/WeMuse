from itertools import combinations

from app.catalog import SCENE_LABELS
from app.engine.filter import constraint_notes
from app.engine.parse import Brief
from app.models import CheckNote, Item, LookCheck, StyleKey


def note(text: str, *items: Item) -> CheckNote:
    return CheckNote(status="conditional_tension", text=text, item_ids=[item.id for item in items])


def checks(items: tuple[Item, ...], brief: Brief, style: StyleKey) -> LookCheck:
    material, layering, occasion, proportion = editorial_notes(items, brief, style)
    notes = [
        *material,
        *layering,
        *occasion,
        *constraint_notes(items, brief),
        *proportion,
    ]
    status = (
        "hard_conflict"
        if any(entry.status == "hard_conflict" for entry in notes)
        else "conditional_tension"
        if notes
        else "compatible"
    )
    if not notes:
        outer = next((item for item in items if item.category == "outer"), items[0])
        shoes = items[-1]
        scene = SCENE_LABELS.get(brief.context.scene, "日常")
        notes.append(
            CheckNote(
                status="compatible",
                item_ids=[outer.id, shoes.id],
                text=f"「{outer.name}」定下外轮廓，「{shoes.name}」收住脚下重心，"
                f"适合{scene}时按这个内外层次穿。",
            )
        )
    return LookCheck(status=status, notes=notes)


def editorial_notes(
    items: tuple[Item, ...],
    brief: Brief,
    style: StyleKey,
) -> tuple[list[CheckNote], list[CheckNote], list[CheckNote], list[CheckNote]]:
    slots = {item.category: item for item in items}
    outer, inner = slots.get("outer"), slots.get("top") or slots.get("onepiece")
    bottom, shoes = slots.get("bottom") or slots.get("onepiece"), slots.get("shoes")
    material, layering, occasion, proportion = [], [], [], []
    bright = [item for item in items if item.materials.sheen.value == "high" or "漆皮" in item.tags]
    for first, second in combinations(bright, 2):
        material.append(
            note(
                f"「{first.name}」与「{second.name}」都容易接光。室内直射光下保留前者做主角，"
                f"让后者只露窄边，或替换成哑面。",
                first,
                second,
            )
        )
    if outer and inner:
        heavy = inner.materials.weight.value == "heavy" or "厚针织" in inner.tags
        if heavy and outer.silhouette in {"fitted", "cropped"}:
            layering.append(
                note(
                    f"「{inner.name}」叠在「{outer.name}」里，抬臂时袖根和袖口可能不够松。"
                    f"先试举手，再决定换薄针织或把外套改成落肩款。",
                    inner,
                    outer,
                )
            )
    if brief.context.scene == "interview":
        for item in items:
            if (
                item.render.texture in {"denim", "sheer", "jersey"}
                or item.materials.sheen.value == "high"
            ):
                occasion.append(
                    note(
                        f"「{item.name}」的表面处理更偏日常。正式面试可把这处换成低光泽的精纺面或磨面皮。",
                        item,
                    )
                )
    if style == "urban_minimal" and sum(item.color.family == "bright" for item in items) > 1:
        accents = [item for item in items if item.color.family == "bright"]
        occasion.append(
            note(
                f"「{accents[0].name}」和「{accents[1].name}」同时跳色，留一件作视线落点。",
                *accents,
            )
        )
    if outer and bottom and outer.silhouette == "oversized" and bottom.silhouette == "wide":
        proportion.append(
            note(
                f"「{outer.name}」与「{bottom.name}」都往外放量。敞开外套露一线内搭腰口，"
                f"坐下也能辨出腰线。",
                outer,
                bottom,
            )
        )
    if bottom and shoes and bottom.render.length == "long" and shoes.render.shape == "tall_boots":
        proportion.append(
            note(
                f"「{bottom.name}」的长下摆可能盖住「{shoes.name}」的靴筒。试走台阶，确保裙边离开靴口。",
                bottom,
                shoes,
            )
        )
    return material, layering, occasion, proportion
