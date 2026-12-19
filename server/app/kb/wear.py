from app.catalog import ITEMS, META, SLOT_LABELS
from app.engine.check import checks
from app.engine.parse import Brief
from app.engine.rank import select
from app.errors import AppError
from app.kb.appearance import anchor_item
from app.kb.taxonomy import shape_label, space_mixed_text
from app.models import Item, LookContext, Weather

LEGACY_SCENE = {
    "airport": "travel",
    "stage": "concert",
    "runway": "party",
    "outdoor": "weekend",
    "sport": "weekend",
    "photo_shoot": "weekend",
    "other": "weekend",
}
LEGACY_STYLE = {
    "minimal": "urban_minimal",
    "clean_fit": "urban_minimal",
    "korean_casual": "urban_minimal",
    "quiet_luxury": "quiet_luxury",
    "old_money": "quiet_luxury",
    "classic_luxury": "quiet_luxury",
    "streetwear": "street",
    "workwear": "utility",
    "gorpcore": "utility",
    "techwear": "utility",
    "athleisure": "athleisure",
    "preppy": "preppy",
    "retro_glam": "retro",
    "y2k": "retro",
    "avant_garde": "avant_romantic",
    "stage_party": "avant_romantic",
    "sweet_cool": "avant_romantic",
    "balletcore": "avant_romantic",
}
STYLE_TIPS = {
    "french_chic": "把直筒牛仔裤和细针织搭在一起，鞋选低跟，领口留一点空隙。",
    "office_siren": "用合肩西装配直筒下装，把细框眼镜或窄皮带留作一个重点。",
    "grunge_rock": "用褪色牛仔配哑面皮靴，做旧留在一件单品上。",
    "new_chinese": "选一件有立领或盘扣的上衣，配素色直筒下装。",
    "dopamine": "先选一件高饱和上衣，再用中性色下装和鞋留出颜色的重心。",
    "boho_chic": "用一件流动感的印花单品做主角，配素面外层和棕色鞋。",
}
LEGACY_STYLE_TIPS = {row["key"]: row["blurb"] for row in META["styles"]}
ACTIVITY_STYLES = {"outdoor": "utility", "sport": "athleisure"}
ACTIVITY_SHOES = {
    "outdoor": {"sneakers", "chunky_sneakers", "ankle_boots"},
    "sport": {"sneakers", "chunky_sneakers"},
}
WINTER_TRAVEL_SCENES = {"travel", "airport"}
WINTER_OUTERS = {"puffer", "coat_long"}
WINTER_BOOTS = {"ankle_boots", "tall_boots"}
SCENE_SUMMARIES = {
    "commute": "基础搭配把正式度放在肩线，内层留一点余量，坐下或抬手都自在。",
    "date": "基础搭配用低对比的暖色把配色放柔，上下只留一处有收束感。",
    "concert": "基础搭配把亮点留在上半身，让下半身经得起走动和久站。",
    "airport": "基础搭配按机舱温差分层，轮廓留松，坐久也不勒。",
    "travel": "基础搭配用容易叠穿的层次应对温差，轮廓留出步行和久坐的余量。",
    "interview": "基础搭配用利落的肩线和低对比配色收住正式度。",
    "party": "基础搭配突出一处有光泽或有肌理的面料，其余部分压低对比。",
    "campus": "基础搭配让内外层能随手增减，配色从相近的明度起步。",
    "weekend": "基础搭配把轮廓放松，靠深浅层次保持利落。",
    "outdoor": "基础搭配优先照顾步幅和天气变化，层次可以随活动强度增减。",
    "sport": "基础搭配按运动强度留出活动余量，再考虑热身前后的温差。",
}
WINTER_TRAVEL_STEP = (
    "winter-travel-warmth",
    "外层要挡风，内层能随室内外温差增减，脚踝要盖住，遇积雪时优先保暖防滑。",
)
FORMAL_STEP = (
    "formal-occasion",
    "选一处缎面或细纹做重点，其余单品压低光泽，坐下时裙摆或裤腿留一点余量。",
)
SCENE_STEPS = {
    "concert": (
        "concert-standing",
        "鞋选包脚的平底款，给久站留一点余量。外套选进场后方便脱下的款式。",
    ),
    "commute": ("commute-walkability", "鞋选低跟或平底，外套留出抬手和坐下的余量。"),
    "airport": (
        "airport-layering",
        "选一件能脱下的宽松外层，内搭不堆领口，下装给久坐留余量。",
    ),
    "travel": ("travel-layering", "用可脱的外层应对室内外温差，下装给久坐留余量。"),
    "interview": (
        "interview-formality",
        "用低光泽的外套和封闭鞋面收住正式度，避免大面积透肤。",
    ),
    "outdoor": ("outdoor-mobility", "用便于活动的裤装配包脚鞋，外层按风雨和温差调整。"),
    "sport": (
        "sport-mobility",
        "上身留出活动余量，鞋按运动项目选，外层可在热身后脱下。",
    ),
}


def step(action: str, text: str, rule_id: str, item_id: str | None = None) -> dict:
    return {
        "action": action,
        "item_id": item_id,
        "text": space_mixed_text(text),
        "rule_id": rule_id,
    }


def wear_block(
    scene: str,
    steps: list[dict],
    *,
    look: dict | None = None,
    status: str = "not_checked",
    citations: list[str] | None = None,
) -> dict:
    return {
        "type": "wear_it",
        "look_id": look["id"] if look else None,
        "scene": scene,
        "steps": steps,
        "check_status": status,
        "generated_by": "rules",
        "citation_ids": look["citation_ids"] if look else citations or [],
    }


def wear_it(scene: str, *, look: dict, items: list[dict]) -> dict:
    steps = []
    if items:
        anchor = anchor_item(items)
        label = shape_label(anchor["category"], anchor["subcategory"])
        color = anchor["color"] or ""
        if scene in {"commute", "interview"} and look["scene"] in {"stage", "party"}:
            text = (
                f"把{color}{label}换成同色系、肩线收得更干净的哑面款，"
                "保留原搭配的颜色重心。"
            )
            steps.append(step("replace", text, "stage-to-day-material", anchor["id"]))
        else:
            steps.append(
                step(
                    "keep",
                    f"保留{color}{label}作为视觉重心，其余单品压低对比。",
                    "keep-outfit-anchor",
                    anchor["id"],
                )
            )
    steps.append(scene_step(scene))
    return wear_block(scene, steps, look=look)


def scene_step(scene: str) -> dict:
    rule, guidance = SCENE_STEPS.get(
        scene,
        ("daily-proportion", "把有明显质感的单品放在主位，鞋和外层各留一个干净轮廓。"),
    )
    return step("add", guidance, rule)


def scene_summary(scene: str, month: int, *, formal: bool) -> str:
    if formal:
        return "基础搭配用干净的轮廓撑住正式度，光泽和纹理集中在一处。"
    if month in {12, 1, 2} and scene in WINTER_TRAVEL_SCENES:
        return "基础搭配先顾室外挡风保暖，再留出进室内能减掉的一层。"
    return SCENE_SUMMARIES.get(scene, "基础搭配只突出一处颜色或质感，其余保持低对比。")


def scene_item_priority(item: Item, scene: str, *, winter: bool, formal: bool) -> float:
    slot, shape, texture = item.category, item.render.shape, item.render.texture
    if winter and scene in WINTER_TRAVEL_SCENES:
        if slot == "outer":
            relaxed = item.silhouette in {"relaxed", "oversized"}
            return (
                0.9 * (shape == "puffer")
                + (1.0 if scene == "airport" else 0.3) * relaxed
            )
        if slot == "shoes":
            return 0.5 * (item.warmth == 5) + 0.5 * (texture == "nylon")
        if slot == "onepiece" or (slot == "bottom" and "裙" in item.name):
            return -1.0
    if formal:
        return (
            0.30 * (item.formality - 3)
            + 0.80 * (slot == "onepiece")
            + 0.70 * (texture in {"satin", "tweed"})
        )
    if scene == "date":
        return (
            0.65 * (slot == "onepiece" or (slot == "bottom" and "裙" in item.name))
            + 0.45 * (item.color.family in {"warm", "earth"})
        )
    if scene == "party":
        return 0.80 * (texture in {"satin", "tweed", "leather"}) + 0.30 * (
            slot == "onepiece"
        )
    if scene in WINTER_TRAVEL_SCENES:
        if slot == "outer":
            return 0.85 * (item.silhouette in {"relaxed", "oversized"})
        if slot == "bottom":
            return 0.65 * (item.silhouette in {"relaxed", "wide"})
        if slot == "shoes":
            return 0.70 * (shape in {"sneakers", "chunky_sneakers"})
    if scene in {"commute", "interview"} and slot in {"outer", "bottom"}:
        return 0.20 * (item.formality - 3)
    return 0.0


def winter_item_priority(item: Item) -> float:
    return 0.45 * (item.render.shape in WINTER_BOOTS) + 0.25 * (
        item.render.shape in WINTER_OUTERS and item.warmth == 5
    )


def topic_wear(scene: str, topic: dict, data: dict) -> dict | None:
    if not data["key_items"] or not data["how_to"]:
        return None
    labels = "、".join(item["label"] for item in data["key_items"])
    steps = [step("add", f"可从这些单品选起：{labels}。", "topic-key-items")]
    steps.extend(
        step("add", row["text"], f"topic-{row['key']}") for row in data["how_to"]
    )
    return wear_block(scene, steps, citations=topic["citation_ids"])


def item_wear(scene: str, target: dict) -> dict | None:
    category = target["category"]
    if category not in {"outer", "onepiece"}:
        return None
    shape = shape_label(category, target["subcategory"])
    label = f"{target['color'] or ''}{target['material'] or ''}{shape}"
    guidance = (
        "内搭选薄针织，裤脚收在鞋面附近，方便走动。"
        if category == "outer"
        else "配低光泽的外层，领口和裙摆留出一点层次。"
    )
    return wear_block(
        scene,
        [
            step(
                "keep",
                f"以{label}为重心，其他单品用低饱和中性色。",
                "described-item-anchor",
            ),
            step("add", guidance, "described-item-layers"),
            scene_step(scene),
        ],
    )


def scene_wear(
    scene: str,
    month: int,
    style_weights: dict | None,
    *,
    style: str | None = None,
    menswear: bool = False,
    formal: bool = False,
) -> tuple[dict, list[Item]]:
    winter = month in {12, 1, 2}
    winter_travel = winter and scene in WINTER_TRAVEL_SCENES
    if style in STYLE_TIPS and not (winter_travel or formal):
        return wear_block(scene, [step("add", STYLE_TIPS[style], "style-wear")]), []
    weather = Weather(
        city="",
        temp_c=4 if winter_travel else 8 if winter else 25 if 6 <= month <= 8 else 16,
        condition="cloudy",
        label="冬季保暖基准" if winter else "当季保暖基准",
    )
    mix = {"urban_minimal": 0.5, "utility": 0.3, "street": 0.2}
    for axis, weight in (style_weights or {}).items():
        if key := LEGACY_STYLE.get(axis):
            mix[key] = mix.get(key, 0) + weight
    style_key = LEGACY_STYLE.get(style) if style else None
    activity_style = ACTIVITY_STYLES.get(scene)
    if focus_style := style_key or activity_style:
        mix = {focus_style: 1.0}
    brief = Brief(
        context=LookContext(scene=LEGACY_SCENE.get(scene, scene), weather=weather),
        mix=mix,
        rejected=frozenset(
            item.id
            for item in ITEMS.values()
            if winter
            and (
                item.render.texture == "linen"
                or "凉鞋" in item.name
                or {"露趾", "open_toe", "peep_toe"}.intersection(item.tags)
            )
            or winter_travel
            and (
                item.category == "outer" and item.render.shape not in WINTER_OUTERS
                or item.category == "shoes" and item.render.shape not in WINTER_BOOTS
            )
            or menswear
            and (item.category == "onepiece" or "裙" in item.name)
            or activity_style
            and (
                activity_style not in item.styles
                or item.category == "onepiece"
                or item.category == "shoes"
                and item.render.shape not in ACTIVITY_SHOES[scene]
            )
        ),
        item_priorities={
            item.id: priority
            for item in ITEMS.values()
            if (
                priority := scene_item_priority(
                    item, scene, winter=winter, formal=formal
                )
                + (winter_item_priority(item) if winter and scene != "sport" else 0)
            )
        },
    )
    steps = []
    items: list[Item] = []
    status = "not_checked"
    try:
        outfit = select(brief, count=1)[0][0]
    except AppError as exc:
        if exc.code != "no_compatible_looks":
            raise
        outfit = None
    if outfit:
        checked = checks(outfit.items, brief, outfit.style)
        if checked.status != "hard_conflict":
            status = checked.status
            items = list(outfit.items)
            names = "、".join(
                f"{SLOT_LABELS[item.category]}选{item.name}" for item in outfit.items
            )
            steps.append(step("add", names + "。", "catalog-scene-outfit"))
            if status == "conditional_tension":
                steps.extend(
                    step("replace", note.text, "catalog-scene-check")
                    for note in checked.notes
                )
    if not steps and style_key and not winter_travel and not formal:
        return wear_block(
            scene, [step("add", LEGACY_STYLE_TIPS[style_key], "style-wear")]
        ), []
    if winter_travel or formal:
        rule, guidance = WINTER_TRAVEL_STEP if winter_travel else FORMAL_STEP
        steps.append(step("add", guidance, rule))
    else:
        steps.append(scene_step(scene))
    return wear_block(scene, steps, status=status), items
