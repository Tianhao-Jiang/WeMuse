from app.catalog import BY_SLOT, SLOT_LABELS
from app.engine.memory import avoids
from app.engine.parse import Brief
from app.models import CheckNote, Item, Slot, Weather

COMMUTE_SHOES = {"loafers", "derby", "ankle_boots", "sneakers"}


def heel_profile(item: Item) -> str | None:
    if item.category != "shoes":
        return None
    for label in ("细跟", "高跟", "平底", "低跟"):
        if label in item.name or label in item.tags:
            return label
    if item.render.shape in {"sneakers", "chunky_sneakers"}:
        return "平底"
    if item.render.shape in COMMUTE_SHOES or "骑士靴" in item.name:
        return "低跟"
    return None


def suits_scene(item: Item, scene: str) -> bool:
    if scene not in item.occasions:
        return False
    if scene == "interview":
        return item.formality >= 3
    if scene == "commute" and item.category == "shoes":
        return (
            item.formality >= 3
            and item.render.shape in COMMUTE_SHOES
            and (item.render.shape != "sneakers" or item.render.texture == "leather")
            and heel_profile(item) in {"平底", "低跟"}
        )
    return True


def interview_formality(items: tuple[Item, ...]) -> bool:
    return sum(item.formality for item in items) >= 4 * len(items)


def average_formality(items: tuple[Item, ...]) -> float:
    return sum(item.formality for item in items) / len(items)


def total_warmth(items: tuple[Item, ...]) -> int:
    return sum(item.warmth for item in items)


def warmth_limits(weather: Weather | None) -> dict[str, int]:
    if weather is None:
        return {}
    effective = weather.temp_c - (3 if weather.condition in {"wind", "snow"} else 0)
    if effective < 5:
        return {"outer": 5, "top": 4, "bottom": 4, "onepiece": 4, "shoes": 4}
    if effective < 12:
        return {"outer": 4, "top": 3, "bottom": 3, "onepiece": 3, "shoes": 3}
    if effective < 20:
        return {"outer": 3, "top": 2, "bottom": 2, "onepiece": 2, "shoes": 2}
    return {}


def outfit_warmth_floor(items: tuple[Item, ...], brief: Brief) -> int:
    if brief.minimum_warmth is None:
        return 0
    limits = warmth_limits(brief.context.weather)
    return max(brief.minimum_warmth, sum(limits.get(item.category, 1) for item in items))


def missing_warmth(item: Item, weather: Weather | None) -> int:
    return max(0, warmth_limits(weather).get(item.category, 1) - item.warmth)


def can_add_layers(item: Item, weather: Weather | None) -> bool:
    deficit = missing_warmth(item, weather)
    if not deficit or weather is None or weather.temp_c < 0:
        return False
    if item.category == "top":
        return True
    if item.category == "bottom":
        return deficit <= 2 and item.silhouette != "fitted"
    return item.render.shape == "slip_dress" and item.render.length == "long" and deficit == 1


def layer_outer(item: Item, weather: Weather | None) -> bool:
    return (
        item.render.shape == "coat_long"
        and item.silhouette in {"straight", "relaxed", "oversized"}
        and not missing_warmth(item, weather)
    )


def layer_boots(item: Item, weather: Weather | None) -> bool:
    return (
        item.render.shape == "tall_boots"
        and not missing_warmth(item, weather)
        and heel_profile(item) in {"平底", "低跟"}
    )


def warmth_adjustment(
    item: Item, slots: dict[Slot, Item], weather: Weather | None
) -> CheckNote | None:
    outer, shoes = slots.get("outer"), slots.get("shoes")
    if weather is None or not can_add_layers(item, weather) or not outer:
        return None
    if not layer_outer(outer, weather):
        return None
    if item.category == "top":
        layers = "内侧加薄羊毛打底，再加一件厚针织，确认大衣袖口有余量"
        support = [outer.id]
    else:
        if not shoes or not layer_boots(shoes, weather):
            return None
        layers = f"加厚保暖连裤袜，配「{shoes.name}」盖住小腿"
        if item.category == "onepiece":
            layers = f"裙内叠贴身高领羊毛针织，{layers}"
        support = [outer.id, shoes.id]
    return CheckNote(
        status="conditional_tension",
        text=f"{weather.label}单穿「{item.name}」偏冷。保留这件时，"
        f"用「{outer.name}」挡风，{layers}。",
        item_ids=[item.id, *support],
    )


def hard_reasons(item: Item, brief: Brief, *, layered: bool = False) -> tuple[str, ...]:
    scene, weather = brief.context.scene, brief.context.weather
    reasons = []
    if item.id in brief.rejected:
        reasons.append(f"「{item.name}」已被排除，换一件同位置单品。")
    minimum = min(5, warmth_limits(weather).get(item.category, 1) + brief.item_warmth_boost)
    if brief.item_warmth_boost and item.warmth < minimum:
        reasons.append(f"「{item.name}」保暖为 {item.warmth} 级，偏好要求至少 {minimum} 级。")
    elif weather and not layered and item.warmth < minimum:
        reasons.append(
            f"「{item.name}」保暖为 {item.warmth} 级，{weather.label}的"
            f"{SLOT_LABELS[item.category]}至少要 {minimum} 级。"
        )
    if weather and weather.condition in {"rain", "snow"}:
        if item.render.texture == "suede":
            reasons.append(
                f"「{item.name}」的绒面遇雨雪容易留水痕，适合换成封闭的皮面或尼龙鞋。"
                if item.category == "shoes"
                else f"「{item.name}」的绒面遇雨雪易留水痕。"
            )
        if item.category == "shoes" and {"露趾", "open_toe", "peep_toe"}.intersection(item.tags):
            reasons.append(f"「{item.name}」的鞋头露趾，雨雪天需要封闭鞋面。")
    formality_minimum = 3 if scene == "interview" else 2
    if brief.formality_boost and item.formality < formality_minimum + 1:
        reasons.append(
            f"「{item.name}」正式度只有 {item.formality} 级，"
            f"偏好要求至少 {formality_minimum + 1} 级。"
        )
    elif scene == "interview" and item.formality < 3:
        reasons.append(f"「{item.name}」正式度只有 {item.formality} 级，面试至少需要 3 级。")
    for memory in brief.memories:
        if memory.scope != "explore" and avoids(item, memory.constraint):
            reasons.append(f"「{item.name}」属于偏好里避开的「{memory.constraint.value}」。")
    return tuple(reasons)


def constraint_notes(items: tuple[Item, ...], brief: Brief) -> list[CheckNote]:
    slots = {item.category: item for item in items}
    adjustments = {
        item.id: adjustment
        for item in items
        if not brief.item_warmth_boost
        and (adjustment := warmth_adjustment(item, slots, brief.context.weather))
    }
    notes = [
        CheckNote(status="hard_conflict", text=reason, item_ids=[item.id])
        for item in items
        for reason in hard_reasons(item, brief, layered=item.id in adjustments)
    ]
    if brief.context.scene == "interview" and not interview_formality(items):
        notes.append(
            CheckNote(
                status="hard_conflict",
                text="面试搭配的平均正式度至少为 4 级，可用挺括外套或皮面鞋提高正式度。",
                item_ids=[item.id for item in items if item.formality < 4],
            )
        )
    if brief.minimum_formality and average_formality(items) < brief.minimum_formality:
        notes.append(
            CheckNote(
                status="hard_conflict",
                text=f"今天这套搭配的平均正式度至少要达到 {brief.minimum_formality:.2f} 级。",
                item_ids=[item.id for item in items],
            )
        )
    if brief.minimum_warmth is not None:
        floor = outfit_warmth_floor(items, brief)
        if total_warmth(items) < floor:
            notes.append(
                CheckNote(
                    status="hard_conflict",
                    text=f"今天这套搭配的总保暖至少要达到 {floor} 级。",
                    item_ids=[item.id for item in items],
                )
            )
    if "outer" in warmth_limits(brief.context.weather) and "outer" not in slots:
        notes.append(
            CheckNote(
                status="hard_conflict",
                text=f"{brief.context.weather.label}需要加一层能挡冷风的外套。",
                item_ids=[item.id for item in items if item.category in {"top", "onepiece"}],
            )
        )
    for locked in brief.locked:
        if not any(item.id == locked.id for item in items):
            notes.append(
                CheckNote(
                    status="hard_conflict",
                    text=f"「{locked.name}」已锁定，需要保留。",
                    item_ids=[locked.id],
                )
            )
    return [*notes, *adjustments.values()]


def eligible(brief: Brief) -> dict[str, tuple[Item, ...]]:
    locks = {item.category: item for item in brief.locked}
    return {
        slot: (locks[slot],)
        if slot in locks
        else tuple(item for item in items if not hard_reasons(item, brief))
        for slot, items in BY_SLOT.items()
    }
