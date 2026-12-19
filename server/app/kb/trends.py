import math
from collections import defaultdict
from collections.abc import Iterable
from datetime import timedelta
from zoneinfo import ZoneInfo

from app.kb.dupes import cosine
from app.kb.taxonomy import GRADE_WEIGHT, shape_label
from app.kb.views import Views

STYLE_COMPANIONS = {
    "old_money": {"quiet_luxury"},
    "quiet_luxury": {"old_money"},
}


def related_topics(
    views: Views,
    entity_ids: Iterable[str],
    looks: list[dict],
    categories: set[str],
    topic_id: str | None,
    *,
    style: str | None = None,
    formal: bool = False,
) -> list[dict]:
    vectors = [dict.fromkeys(look["style_tags"], 1.0) for look in looks]
    if style:
        vectors.append({style: 1.0})
    asked = set(categories)
    categories = categories | {
        item["category"] for look in looks for item in views.look_items[look["id"]]
    }
    for key in entity_ids:
        data = views.s.records[key]
        if vector := data.get("style_vec"):
            vectors.append(vector)
        if key.startswith("brand:"):
            categories.update(views.brand(key)["categories"])
        elif key.startswith("topic:"):
            vectors.append(dict.fromkeys(data["style_tags"], 1.0))
            categories.update(item["category"] for item in data["key_items"])

    ranked = []
    for key in views.s.of("topic"):
        if key == topic_id:
            continue
        data = views.s.records[key]
        tags = set(data["style_tags"])
        if formal and "workwear" in tags:
            continue
        vector = dict.fromkeys(data["style_tags"], 1.0)
        similarity = max((cosine(vector, other) for other in vectors), default=0.0)
        topic_categories = {item["category"] for item in data["key_items"]}
        overlap = categories & topic_categories
        # The item the user asked about is enough on its own; categories inferred from looks or
        # brand coverage (every brand has "outer") also need some shared style.
        if (
            similarity >= 0.3
            or asked & topic_categories
            or (overlap and similarity > 0)
        ):
            ranked.append(
                (
                    bool(style and style not in tags),
                    -len(tags & STYLE_COMPANIONS.get(style, set())),
                    -similarity,
                    -len(overlap),
                    key,
                )
            )
    return [
        views.topic(key, include_brand_citations=False)
        for *_, key in sorted(ranked)[:2]
    ]


def trends(
    views: Views, window: str, kind: str | None = None, scene: str | None = None
) -> dict:
    s = views.s
    today = s.now.astimezone(ZoneInfo("Asia/Shanghai")).date()
    size = timedelta(days=int(window[:-1]))
    start, previous = today - size, today - 2 * size
    time_range = {
        "start": start.isoformat(),
        "end_exclusive": today.isoformat(),
        "previous_start": previous.isoformat(),
        "timezone": "Asia/Shanghai",
    }
    counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    families: dict[str, set[str]] = defaultdict(set)
    cards: dict[str, dict] = {}
    refs: dict[str, list[str]] = defaultdict(list)
    grades: dict[str, list[float]] = defaultdict(list)
    total = [0, 0]
    total_families = set()
    for look in views.looks.values():
        if scene and look["scene"] != scene:
            continue
        identity = s.fact(look["id"], "/identity", minimum=2)
        if not identity:
            continue
        ids = identity["citation_ids"]
        mentions: dict[str, str] = {}
        for cid in ids:
            day = (s.citations[cid]["published_at"] or "")[:10] or look["date"]
            if (
                day
                and time_range["previous_start"] <= day < time_range["end_exclusive"]
            ):
                family = s.families[cid]
                mentions[family] = min(day, mentions.get(family, day))
        if not mentions:
            continue
        bucket = int(min(mentions.values()) < time_range["start"])
        total[bucket] += 1
        total_families.update(mentions)
        dimensions = [
            (f"trend:look:{look['id']}", "look", look["id"], look["title"], ids)
        ]
        for field in ("person", "event"):
            if key := look[f"{field}_id"]:
                dimensions.append(
                    (
                        f"trend:{field}:{key}",
                        field,
                        key,
                        look[f"{field}_label"],
                        ids + s.fact(key, "/identity")["citation_ids"],
                    )
                )
        for item in views.look_items[look["id"]]:
            cat, shape = item["category"], item["subcategory"]
            dimensions.append(
                (
                    f"trend:item:{cat}:{shape}",
                    "item",
                    None,
                    shape_label(cat, shape),
                    ids + item["field_refs"]["subcategory"]["citation_ids"],
                )
            )
            if brand := item["brand"]:
                dimensions.append(
                    (
                        f"trend:brand:{brand['id']}",
                        "brand",
                        brand["id"],
                        brand["label"],
                        item["field_refs"]["brand"]["citation_ids"],
                    )
                )
        counted = set()
        for key, group, entity, label, supporting in dimensions:
            if kind and group != kind:
                continue
            source_families = {s.families[cid] for cid in supporting}
            if group == "look" and len(mentions) < 2:
                continue
            if group == "look":
                for day in mentions.values():
                    counts[key][int(day < time_range["start"])] += 1
            elif key not in counted:
                counts[key][bucket] += 1
            counted.add(key)
            if bucket == 0 or group == "look":
                families[key].update(source_families)
            grades[key].extend(
                GRADE_WEIGHT[s.citations[cid]["grade"]] for cid in supporting
            )
            refs[key].extend(supporting)
            cards.setdefault(
                key,
                {
                    "id": key,
                    "kind": group,
                    "entity_id": entity,
                    "label": label,
                    "image_url": look["image_url"] if group == "look" else None,
                    "window_start": time_range["start"],
                    "window_end_exclusive": time_range["end_exclusive"],
                },
            )
    coverage = {
        "status": "ready"
        if min(total) >= 5 and len(total_families) >= 3
        else "insufficient_coverage",
        "current_looks": total[0],
        "previous_looks": total[1],
        "source_families": len(total_families),
        "measure": "kb_look_mentions",
    }
    result = []
    if coverage["status"] == "ready":
        for key, card in cards.items():
            current, old = counts[key]
            if current < 2 or len(families[key]) < 2:
                continue
            score = max(0.0, math.log((current + 2) / (old + 2))) * math.log1p(current)
            result.append(
                {
                    **card,
                    "metric": {
                        "type": "kb_look_mentions",
                        "current": current,
                        "previous": old,
                        "growth_pct": round((current - old) / old * 100, 2)
                        if old
                        else None,
                        "state": "new"
                        if not old
                        else "rising"
                        if current > old
                        else "steady",
                    },
                    "score": round(score * sum(grades[key]) / len(grades[key]), 6),
                    "citation_ids": list(dict.fromkeys(refs[key])),
                }
            )
    result.sort(key=lambda card: (-card["score"], card["id"]))
    if kind is None:
        positions: dict[str, int] = defaultdict(int)
        rank = {}
        for card in result:
            positions[card["kind"]] += 1
            rank[card["id"]] = positions[card["kind"]]
        result.sort(key=lambda card: (rank[card["id"]], -card["score"], card["id"]))
    return {"data": result, "coverage": coverage, "window": time_range}
