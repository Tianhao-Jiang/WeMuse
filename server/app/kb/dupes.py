import math

from app.catalog import SILHOUETTE_LABELS
from app.kb.projection import citation_ids
from app.kb.taxonomy import (
    GRADES,
    STYLE_NAMES,
    shape_label,
    space_mixed_text,
)
from app.kb.views import Views

REGULAR_BANDS = ((99, 399), (350, 1200), (1200, 3500), (3500, 10000))
OUTER_BANDS = ((299, 699), (600, 2200), (2000, 6000), (6000, 18000))
MIN_STYLE_COSINE = 0.25


def cosine(a: dict, b: dict) -> float:
    denominator = math.hypot(*a.values()) * math.hypot(*b.values())
    return (
        sum(value * b.get(key, 0) for key, value in a.items()) / denominator
        if denominator
        else 0.0
    )


def jaccard(a: list, b: list) -> float | None:
    union = set(a) | set(b)
    return len(set(a) & set(b)) / len(union) if union else None


def price_band(brand: dict, category: str | None = None) -> dict | None:
    if band := brand["price_band_cny"]:
        return band
    if brand["tier"] in {1, 2, 3, 4}:
        bands = OUTER_BANDS if category in {"outer", "shoes"} else REGULAR_BANDS
        low, high = bands[brand["tier"] - 1]
        return {"min_minor": low * 100, "max_minor": high * 100}
    return None


def signature_items(views: Views, brand: dict) -> list[dict]:
    key = brand["id"]
    return [
        item
        for item in views.s.records[key]["signature_items"]
        if item["category"] in brand["categories"]
        and (
            (path := f"/signature_items/{item['key']}") not in views.s.declared[key]
            or views.s.fact(key, path)
        )
    ]


def signature_categories(views: Views, brand: dict) -> list[str]:
    return [item["category"] for item in signature_items(views, brand)]


def neighbors(
    views: Views,
    key: str,
    *,
    budget: bool = False,
    category: str | None = None,
    budget_cny: int | None = None,
    limit: int = 12,
    style_tags: list[str] | None = None,
) -> list[dict]:
    s = views.s
    original = views.brand(key)
    seed = s.records[key]
    edge = seed["dupe_brands" if budget else "peers"]
    fallback = (
        style_tags is not None
        and category is not None
        and not any(seed["style_vec"].values())
    )
    if category is None and original["tier"] is None:
        return []
    categories = signature_categories(views, original)
    look_vector = dict.fromkeys(style_tags or (), 1.0)
    ranked = []
    for candidate_id in s.of("brand"):
        if candidate_id == key or s.records[candidate_id]["status"] == "paused":
            continue
        candidate = views.brand(candidate_id)
        data = s.records[candidate_id]
        covered = sorted(set(original["categories"]) & set(candidate["categories"]))
        if category and category not in candidate["categories"]:
            continue
        tier, base = candidate["tier"], original["tier"]
        if category is None:
            if tier is None or (tier >= base if budget else tier != base):
                continue
            if original["categories"] and not covered:
                continue
        elif fallback:
            covered = [category]
            if budget:
                if tier not in (1, 2) or (base is not None and tier >= base):
                    continue
            elif base is None or tier not in (base, base - 1):
                continue
        elif original["categories"] and not covered:
            continue
        elif tier is not None and base is not None:
            if (budget and tier >= base) or (
                not budget and tier not in (base, base - 1)
            ):
                continue
        elif budget or candidate_id not in edge:
            continue
        band = price_band(candidate, category)
        if budget_cny is not None and (
            not band
            or band["min_minor" if category else "max_minor"] > budget_cny * 100
        ):
            continue
        fallback_score = cosine(look_vector, data["style_vec"]) if fallback else 0.0
        if fallback and fallback_score < MIN_STYLE_COSINE:
            continue
        if candidate_id in edge:
            score, basis = None, "editorial_override"
            order = (0, edge.index(candidate_id), candidate_id)
        elif fallback:
            score = fallback_score
            basis = "vector"
            order = (
                1,
                -score,
                band["min_minor"] if budget_cny is not None else 0,
                candidate_id,
            )
        else:
            if not any(seed["style_vec"].values()) or not any(
                data["style_vec"].values()
            ):
                continue
            channels = [
                row["kind"]
                for row in data["channels_cn"]
                if s.fact(candidate_id, f"/channels_cn/{row['key']}", minimum=2)
            ]
            accessible = {"easy_cn": 1.0, "buyer_shop": 0.5, "cross_border": 0.0}.get(
                data["buy_difficulty_cn"]
            )
            if channels:
                accessible = 0.5 if set(channels) == {"marketplace_search"} else 1.0
            parts = (
                (0.65, cosine(seed["style_vec"], data["style_vec"])),
                (0.20, jaccard(original["scene_tags"], candidate["scene_tags"])),
                (0.10, jaccard(original["categories"], candidate["categories"])),
                (0.05, accessible),
            )
            score = sum(
                weight * value for weight, value in parts if value is not None
            ) / sum(weight for weight, value in parts if value is not None)
            signature = signature_categories(views, candidate)
            if category is None and categories and signature:
                score *= 0.88 + 0.12 * jaccard(categories, signature)
            if score < (0.55 if budget else 0.65):
                continue
            basis, order = "vector", (1, -score, candidate_id)
        ranked.append(
            (
                order,
                {
                    "brand": candidate,
                    "score": round(score, 4) if score is not None else None,
                    "basis": basis,
                    "covered_categories": covered,
                    "citation_ids": citation_ids([original, candidate]),
                },
            )
        )
    ranked.sort(key=lambda pair: pair[0])
    return [card for _, card in ranked[:limit]]


def style_matches(
    views: Views, item: dict, style_tags: list[str], budget_cny: int | None
) -> list[dict]:
    if not style_tags and budget_cny is None:
        return []
    target = dict.fromkeys(style_tags, 1.0)
    category = item["category"]
    ranked = []
    for key in views.s.of("brand"):
        data = views.s.records[key]
        brand = views.brand(key)
        if data["status"] == "paused" or category not in brand["categories"]:
            continue
        band = price_band(brand, category)
        if budget_cny is not None and (
            not band or band["min_minor"] > budget_cny * 100
        ):
            continue
        score = cosine(target, data["style_vec"])
        if target and score < 0.5 and budget_cny is None:
            continue
        # A budget alone is not a style match: a basics label should not stand in for a party dress.
        if target and budget_cny is not None and score < MIN_STYLE_COSINE:
            continue
        signature = any(
            row["category"] == category and row["subcategory"] == item["subcategory"]
            for row in data["signature_items"]
        )
        ranked.append(((-score, not signature, brand["tier"] or 6, key), brand))
    ranked.sort()
    if budget_cny is None:
        # With no known source brand or budget, "similar" means attainable designer tiers, not luxury.
        mid = [row for row in ranked if row[1]["tier"] in (3, 4)]
        ranked = mid or [row for row in ranked if row[1]["tier"] != 5] or ranked
    return [brand for _, brand in ranked[:2]]


def release_option(
    views: Views, item: dict, shape: str, budget_cny: int | None
) -> tuple[dict, bool] | None:
    original = item.get("brand")
    refs = item.get("field_refs", {})
    offer = refs.get("offer")
    availability = item.get("availability")
    if (
        not original
        or not offer
        or GRADES[offer["grade"]] < GRADES["reported"]
        or availability not in {"preorder", "in_stock"}
    ):
        return None

    product = item["product_name"]
    price = item["price"]
    release = "官方复刻款" if item["offer_relation"] == "official_reissue" else "该款"
    state = "开放预售" if availability == "preorder" else "在售"
    observed_on = item["availability_observed_on"]
    reason = f"{observed_on} 的记录显示{release}{state}。"
    reference_only = False
    if budget_cny is not None:
        if not price or price["currency"] != "CNY":
            reason = "暂无可与预算核对的人民币报价，仅作价格参考"
            reference_only = True
        elif price["amount_minor"] > budget_cny * 100:
            reason = "超出预算，仅作价格参考"
            reference_only = True

    return {
        "level": "exact",
        "kind": "original_release",
        "label": space_mixed_text(product or f"{original['label']} · {shape}"),
        "brand": original,
        "product_id": None,
        "url": item["offer_url"],
        "price": price,
        "estimated_price_cny": None,
        "availability": availability,
        "availability_observed_on": observed_on,
        "offer_relation": item["offer_relation"],
        "keywords": [],
        "reason": reason,
        "citation_ids": citation_ids(
            [
                refs.get("brand"),
                views.s.fact(original["id"], "/identity"),
                offer,
                refs.get("price") if price else None,
                refs.get("product_name" if product else "subcategory"),
            ]
        ),
    }, reference_only


def alternatives(
    views: Views,
    item: dict,
    budget_cny: int | None = None,
    *,
    style_tags: list[str] | None = None,
) -> list[dict]:
    category = item["category"]
    shape = shape_label(category, item["subcategory"])
    tokens = dict.fromkeys(
        filter(None, (item.get("color"), item.get("material"), shape))
    )
    keyword = space_mixed_text(" ".join(tokens))
    cut = SILHOUETTE_LABELS.get(item.get("silhouette"), "")
    material = item.get("material") or ""
    refs = citation_ids(
        [
            item.get("field_refs", {}).get(name)
            for name in (
                "category",
                "subcategory",
                "color",
                "material",
                "silhouette",
            )
        ]
    )
    options = []
    release, reference_only = release_option(views, item, shape, budget_cny) or (
        None,
        False,
    )
    if release and not reference_only:
        options.append(release)
    original = item.get("brand")
    fallback = (
        original
        and style_tags is not None
        and not any(views.s.records[original["id"]]["style_vec"].values())
    )
    for low in (False, True):
        if original:
            matches = neighbors(
                views,
                original["id"],
                budget=low,
                category=category,
                budget_cny=budget_cny,
                limit=4 if low and fallback and budget_cny is not None else 2,
                style_tags=style_tags,
            )
        elif low == (budget_cny is not None):
            matches = [
                {"brand": brand, "citation_ids": brand["citation_ids"]}
                for brand in style_matches(views, item, style_tags or [], budget_cny)
            ]
        else:
            continue
        for match in matches:
            brand = match["brand"]
            band = price_band(brand, category)
            tier = f"T{brand['tier']} 价位，" if brand["tier"] else ""
            vector = views.s.records[brand["id"]]["style_vec"]
            shared = next(
                (STYLE_NAMES[tag] for tag in style_tags or () if vector.get(tag)), ""
            )
            if not original and shared:
                reason = f"{tier}可以从{shared}风格的{material}{shape}找起，先看版型。"
            elif material or cut:
                reason = f"{tier}挑{cut}{material}{shape}，更接近原造型。"
            else:
                color = "同色系" if item.get("color") else ""
                reason = f"{tier}先找{color}{shape}，再对照版型。"
            if budget_cny is not None and band and band["max_minor"] > budget_cny * 100:
                reason += f"搜款时筛选 {budget_cny} 元以内。"
            if low and budget_cny is not None:
                options = [
                    option
                    for option in options
                    if option["level"] != "similar"
                    or option["brand"]["id"] != brand["id"]
                ]
            options.append(
                {
                    "level": "budget" if low else "similar",
                    "kind": "brand_hint",
                    "label": space_mixed_text(f"{brand['name']} · {shape}"),
                    "brand": views.s.ref(brand["id"]),
                    "product_id": None,
                    "url": None,
                    "price": None,
                    "estimated_price_cny": {**band, "basis": "editorial_band"}
                    if band
                    else None,
                    "availability": "unknown",
                    "availability_observed_on": None,
                    "offer_relation": None,
                    "keywords": [
                        {
                            "platform": "taobao",
                            "query": space_mixed_text(f"{brand['name']} {keyword}"),
                        }
                    ],
                    "reason": space_mixed_text(reason),
                    "citation_ids": citation_ids([match, {"citation_ids": refs}]),
                }
            )
    options.append(
        {
            "level": "budget" if budget_cny else "similar",
            "kind": "search_hint",
            "label": space_mixed_text(
                f"按{'预算和' if budget_cny else ''}特征搜{shape}"
            ),
            "brand": None,
            "product_id": None,
            "url": None,
            "price": None,
            "estimated_price_cny": None,
            "availability": "unknown",
            "availability_observed_on": None,
            "offer_relation": None,
            "keywords": [
                {"platform": "taobao", "query": keyword},
                {"platform": "jd", "query": keyword},
            ],
            "reason": (
                f"先对照颜色和廓形，再在平台筛选 {budget_cny} 元以内的款式。"
                if budget_cny
                else "先对照颜色和面料，再按版型缩小范围。"
            ),
            "citation_ids": refs,
        }
    )
    if release and reference_only:
        options.append(release)
    return options


def item_similarity(left: dict, right: dict) -> float:
    if left["category"] != right["category"]:
        return 0.0
    a, b = left.get("subcategory"), right.get("subcategory")
    if not a or not b or "other" in (a, b):
        return 0.0
    shapes = {
        frozenset(pair)
        for pair in (
            ("mini_dress", "slip_dress"),
            ("midi_dress", "knit_dress"),
            ("shirt", "blouse"),
            ("bomber", "shacket"),
            ("ankle_boots", "tall_boots"),
        )
    }
    features = [(0.28, 1.0 if a == b else 0.6 if frozenset((a, b)) in shapes else 0.0)]
    for field, weight in (
        ("color_hex", 0.14),
        ("material", 0.18),
        ("silhouette", 0.18),
    ):
        a, b = left.get(field), right.get(field)
        if not a or not b:
            continue
        similarity = float(a == b)
        if field == "color_hex" and a != b:
            delta = math.dist(bytes.fromhex(a[1:]), bytes.fromhex(b[1:]))
            similarity = 0.8 if delta <= 70 else 0.0
        elif (
            field == "material"
            and a != b
            and (a in b or b in a)
            or field == "silhouette"
            and frozenset((a, b))
            in {
                frozenset(("relaxed", "oversized")),
                frozenset(("relaxed", "straight")),
                frozenset(("straight", "fitted")),
            }
        ):
            similarity = 0.5
        features.append((weight, similarity))
    if left.get("details") and right.get("details"):
        features.append((0.10, jaccard(left["details"], right["details"])))
    if len(features) < 2:
        return 0.0
    return sum(weight * score for weight, score in features) / sum(
        weight for weight, _ in features
    )
