from app.catalog import SCENE_LABELS, SHAPE_LABELS, SILHOUETTE_LABELS, TEXTURE_LABELS
from app.engine.filter import heel_profile
from app.models import Item, LookCheck, Scene

SHEEN = {"matte": "哑光", "soft": "微光", "high": "高光"}
COLOR_AREAS = {
    "outer": "外轮廓",
    "top": "上半身",
    "bottom": "下半身",
    "onepiece": "全身主色",
    "shoes": "脚下",
}


def luminance(item: Item) -> float:
    red, green, blue = bytes.fromhex(item.color.hex[1:])
    return (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255


def swap_reason(current: Item, target: Item, report: LookCheck, scene: Scene | None) -> str:
    differences, conditions = [], []
    old_texture, new_texture = current.render.texture, target.render.texture
    if old_texture != new_texture:
        differences.append(f"{TEXTURE_LABELS[old_texture]}换成{TEXTURE_LABELS[new_texture]}")
    else:
        old_weave, new_weave = (
            current.materials.weave.value,
            target.materials.weave.value,
        )
        if old_weave and new_weave and old_weave != new_weave:
            differences.append(f"同为{TEXTURE_LABELS[new_texture]}，{old_weave}换成{new_weave}")

    old_sheen, new_sheen = current.materials.sheen.value, target.materials.sheen.value
    if old_sheen in SHEEN and new_sheen in SHEEN and old_sheen != new_sheen:
        brighter = tuple(SHEEN).index(new_sheen) > tuple(SHEEN).index(old_sheen)
        differences.append(f"{SHEEN[old_sheen]}换成{SHEEN[new_sheen]}")
        conditions.append(
            "想留一处反光时可换，直射光下其余单品宜用低光泽面料"
            if brighter
            else "灯光较亮时可用它压低局部反光"
        )

    if current.color.name != target.color.name:
        shift = luminance(target) - luminance(current)
        area = COLOR_AREAS[target.category]
        impact = (
            f"提亮{area}"
            if shift > 0.06
            else f"压低{area}的明度"
            if shift < -0.06
            else (f"在相近明度下改变{area}的色调")
        )
        differences.append(f"{current.color.name}换成{target.color.name}，{impact}")

    old_heel, new_heel = heel_profile(current), heel_profile(target)
    if old_heel != new_heel and new_heel:
        differences.append(f"{old_heel}换成{new_heel}" if old_heel else f"鞋跟改为{new_heel}")
        if new_heel in {"平底", "低跟"}:
            conditions.append("步行较多时，脚下更稳")
        else:
            conditions.append("步行距离短、路面平整时再选，重心会更靠前")

    if current.formality != target.formality:
        differences.append(f"正式度从 {current.formality} 到 {target.formality} 级")
        if target.formality > current.formality:
            conditions.append(
                "面试时可收紧整套的正式感"
                if "interview" in target.occasions
                else "想把休闲搭配穿得更利落时可换"
            )
        else:
            conditions.append("着装要求较宽松时可换，整套会更松弛")

    if current.warmth != target.warmth:
        differences.append(f"保暖从 {current.warmth} 到 {target.warmth} 级")
        conditions.append(
            "户外停留较久时，这一层能补保暖"
            if target.warmth > current.warmth
            else "转到有暖气的室内或气温回升时，这一层更轻便"
        )

    if current.render.shape != target.render.shape:
        differences.append(
            f"{SHAPE_LABELS[current.render.shape]}换成{SHAPE_LABELS[target.render.shape]}"
        )
    elif current.silhouette != target.silhouette:
        differences.append(
            f"版型由{SILHOUETTE_LABELS[current.silhouette]}改为"
            f"{SILHOUETTE_LABELS[target.silhouette]}"
        )

    if not differences:
        differences.append(
            f"换后保留{target.color.name}和{SHAPE_LABELS[target.render.shape]}，"
            f"{COLOR_AREAS[target.category]}的轮廓与明度变化小"
        )

    notes = [note for note in report.notes if note.status == report.status]
    if report.status != "compatible":
        condition = next((note.text for note in notes if target.id in note.item_ids), notes[0].text)
    elif conditions:
        condition = "。".join(conditions[:2]) + "。"
    elif target.category == "shoes":
        condition = "保留原裤长或裙长时，走几步确认下摆离开鞋口。"
    else:
        occasion = SCENE_LABELS.get(
            scene if scene in target.occasions else next(iter(target.occasions), None)
        )
        condition = (
            f"用于{occasion}时，可保留其余单品的色块比例。"
            if occasion
            else ("想保留其余单品的色块比例时可换。")
        )
    return f"换「{target.name}」，" + "，".join(differences) + f"。{condition}"
