import re
from dataclasses import dataclass

from app.engine.nl import SLOT_ALIASES
from app.kb.appearance import COLOR_PATTERN, COLORS, requested_item_label
from app.kb.projection import citation_ids, unique
from app.kb.taxonomy import (
    CATEGORY_NAMES,
    GRADE_LABELS,
    STYLE_NAMES,
    WEIGHT,
    shape_label,
    space_mixed_text,
)
from app.kb.views import Views

COUNTRIES = {
    "AT": "奥地利",
    "AU": "澳大利亚",
    "BE": "比利时",
    "CA": "加拿大",
    "CN": "中国",
    "DE": "德国",
    "DK": "丹麦",
    "ES": "西班牙",
    "FI": "芬兰",
    "FR": "法国",
    "GB": "英国",
    "HK": "中国香港",
    "IT": "意大利",
    "JP": "日本",
    "KR": "韩国",
    "NL": "荷兰",
    "NO": "挪威",
    "NZ": "新西兰",
    "SE": "瑞典",
    "TW": "中国台湾",
    "US": "美国",
    "VN": "越南",
}


@dataclass(frozen=True)
class Claim:
    value: str
    citations: list[str]


def item_description(item: dict, refs: dict) -> str:
    category = item["category"]
    shape = shape_label(category, item["subcategory"])
    features = []
    for field in ("color", "material", "details"):
        if field in refs:
            value = item[field][0] if field == "details" else item[field]
            if value not in shape:
                features = [feature for feature in features if feature not in value]
                features.append(value)
    if "color" in refs and item["color"] in features:
        color = item["color"].removesuffix("色")
        color = COLORS.get(color, color)
        rest = "".join(feature for feature in features if feature != item["color"])
        if any(
            (len(match[0]) > 1 or rest[match.end() :].startswith("色"))
            and (COLORS[match[0]].endswith(color) or color.endswith(COLORS[match[0]]))
            for match in COLOR_PATTERN.finditer(rest)
        ):
            features.remove(item["color"])
    description = "".join(features)
    endings = (
        CATEGORY_NAMES[category],
        *(word for word in SLOT_ALIASES.get(category, ()) if shape.endswith(word)),
    )
    if shape not in description and not description.endswith(endings):
        description += shape
    return description


def look_claim(v: Views, block: dict, preferred_items: list[dict]) -> Claim | None:
    look = block["look"]
    identity = v.s.fact(look["id"], "/identity", minimum=2)
    if not identity or look["verification"] not in GRADE_LABELS:
        return None
    preferred = {item["id"] for item in preferred_items}
    items = sorted(
        block["items"],
        key=lambda item: (item["id"] not in preferred, -WEIGHT[item["category"]]),
    )
    for item in items:
        refs = {
            field: fact
            for field, fact in item["field_refs"].items()
            if fact["grade"] in GRADE_LABELS
        }
        if {"category", "subcategory"} <= refs.keys():
            break
    else:
        return None

    facts = [identity, refs["category"], refs["subcategory"]]
    date = ""
    if look["date"]:
        year, month, day = (int(part) for part in look["date"].split("-"))
        date = f"{year} 年 {month} 月 {day} 日，"
    subject_id = look["person_id"]
    subject = ""
    names: list[str] = []
    if person := v.s.fact(subject_id, "/identity", minimum=2):
        record = v.s.records.get(subject_id) or {}
        # The UI is Chinese: prefer the Chinese name when the record has one (张元英 over Jang Wonyoung).
        subject = record.get("name_zh") or look["person_label"]
        names = [name for name in (record.get("name_zh"), look["person_label"]) if name]
        facts.append(person)
    event_id = look["event_id"]
    event_name = ""
    if event_id and (event := v.s.fact(event_id, "/identity", minimum=2)):
        event_name = look["event_label"]
        for name in names:
            # Event titles often start with the person's name; don't say it twice.
            event_name = event_name.replace(name, "").strip(" ·")
        facts.append(event)
    description = item_description(item, refs)
    facts.extend(
        refs[field] for field in ("color", "material", "details") if field in refs
    )
    if subject:
        who = f"{subject}在{event_name}" if event_name else subject
        text = f"{who}穿了{description}"
    else:
        outfit = f"{event_name}的造型" if event_name else "这套造型"
        text = f"{outfit}用了{description}"
    if "brand" in refs and item["brand"]:
        grade = GRADE_LABELS[refs["brand"]["grade"]]
        text += f"，品牌为{item['brand']['label']}（{grade}）"
        facts.extend([refs["brand"], v.s.fact(item["brand"]["id"], "/identity")])
        if "offer" in refs and item["availability"] in {"preorder", "in_stock"}:
            _, month, day = item["availability_observed_on"].split("-")
            release = (
                "官方复刻款" if item["offer_relation"] == "official_reissue" else "该款"
            )
            state = "开放预售" if item["availability"] == "preorder" else "在售"
            text += f"，{int(month)} 月 {int(day)} 日的记录显示{release}{state}"
            facts.append(refs["offer"])
    return Claim(f"{date}{text}。", citation_ids(facts))


def first_sentence(text: str) -> str:
    return re.split(r"[。！？!?\n]|[.．](?=\s|[\u3400-\u9fff]|$)", text, maxsplit=1)[
        0
    ].rstrip()


# Brand scene tags are editorial; stage/runway/other describe where looks were seen, not
# where a reader would wear the brand, so they stay out of the summary sentence.
BRAND_SCENE_ZH = {
    "commute": "通勤",
    "date": "约会",
    "concert": "演唱会",
    "interview": "正式场合",
    "weekend": "周末出街",
    "travel": "旅行",
    "party": "派对",
    "campus": "校园",
    "airport": "机场",
    "outdoor": "户外",
    "sport": "运动",
    "photo_shoot": "拍照出片",
}


def brand_claim(profile: dict) -> Claim:
    brand = profile["brand"]
    details = []
    if country := brand["country"]:
        details.append(COUNTRIES.get(country, country))
    if brand["tier"] is not None:
        details.append(f"T{brand['tier']}")
    if band := brand["price_band_cny"]:
        amounts = [
            f"{band[key] / 100:,.2f}".rstrip("0").rstrip(".")
            for key in ("min_minor", "max_minor")
        ]
        details.append(f"编辑价格带 ¥{amounts[0]}–{amounts[1]}")
    text = (
        f"{brand['name']}：{' · '.join(details)}。" if details else f"{brand['name']}。"
    )
    scenes = [
        BRAND_SCENE_ZH[key]
        for key in brand.get("scene_tags") or []
        if key in BRAND_SCENE_ZH
    ]
    if scenes:
        text += f"编辑判断更适合{'、'.join(scenes[:4])}。"
    peers, substitutes = profile["peers"][:2], profile["dupe_brands"][:2]
    for label, matches in (("同档可以看", peers), ("更平价的替代有", substitutes)):
        if matches:
            text += f"{label}{'、'.join(row['brand']['name'] for row in matches)}。"
    if not (details or peers or substitutes):
        text = f"{brand['name']}的价位资料暂无记录。"
    return Claim(text, citation_ids([brand, peers, substitutes]))


def rules_summary(
    v: Views,
    notes: list[dict],
    looks: list[dict],
    brand_profile: dict | None,
    topic: dict | None,
    scene_wear: dict | None,
    *,
    brands: dict | None,
    style: str | None,
    budget: int | None,
    scene_guidance: str | None,
    target: dict,
    preferred_items: dict[str, list[dict]],
) -> tuple[dict | None, list[Claim]]:
    claims = []
    featured = brands["brands"][:3] if brands else []
    names = "、".join(row["brand"]["name"] for row in featured)
    refs = unique([cid for row in featured for cid in row["citation_ids"]])
    if brand_profile:
        claims.append(brand_claim(brand_profile))
    elif budget is not None:
        label = requested_item_label(target["category"], target["subcategory"])
        if featured:
            claims.append(
                Claim(
                    f"{budget} 元内买{label}，可以先看 {names}（编辑价格带）。",
                    refs,
                )
            )
        else:
            claims.append(
                Claim(f"{budget} 元内买{label}，库内符合编辑价带的品牌资料有限。", [])
            )
    elif style:
        if featured:
            claims.append(
                Claim(
                    f"{STYLE_NAMES[style]}：可以先看 {names}（编辑分析）。",
                    refs,
                )
            )
        else:
            tip = first_sentence(scene_wear["steps"][0]["text"])
            claims.append(Claim(f"{STYLE_NAMES[style]}：{tip}（编辑分析）。", []))
    else:
        for block in looks:
            if claim := look_claim(
                v, block, preferred_items.get(block["look"]["id"], [])
            ):
                claims.append(claim)
                break
        if scene_guidance:
            claims.append(Claim(scene_guidance, []))
    if not claims:
        if topic:
            description = first_sentence(topic["summary"])
            identity = v.s.fact(topic["id"], "/identity")
            text = f"{topic['name']}：{description}。"
            if how_to := v.s.records[topic["id"]]["how_to"]:
                tip = how_to[0]["text"].rstrip("。．.")
                text += f"穿法上，{tip}。"
            claims.append(Claim(text, citation_ids(identity)))
        elif notes:
            return None, []
        else:
            claims.append(Claim("先用已确认的品类和颜色找接近的版型，再对照面料。", []))
    return {
        "type": "summary",
        "text": space_mixed_text("".join(claim.value for claim in claims)),
        "generated_by": "rules",
        "citation_ids": unique([cid for claim in claims for cid in claim.citations]),
    }, [claim for claim in claims if claim.citations]
