import json
from functools import cached_property

from app.catalog import DATA
from app.kb.appearance import matches_topic_item
from app.kb.projection import Snapshot, aliases, citation_ids
from app.kb.schemas import Appearance
from app.kb.taxonomy import GRADES, WEIGHT, color_hex


def hot_queries() -> list[dict]:
    try:
        raw = json.loads((DATA / "demo" / "hot_queries.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if isinstance(raw, dict):
        raw = raw.get("hot_queries")
    if not isinstance(raw, list):
        return []
    return [
        {"label": row["label"], "query": row["query"]}
        for row in raw
        if isinstance(row, dict)
        and all(
            isinstance(row.get(key), str) and 1 <= len(row[key]) <= 500
            for key in ("label", "query")
        )
    ][:12]


def top_tags(data: dict) -> list[str]:
    vec = data["style_vec"]
    return sorted(
        (key for key in vec if vec[key] > 0), key=lambda key: (-vec[key], key)
    )[:4]


def evidence_rows(s: Snapshot, key: str, field: str, minimum: int = 0) -> list[dict]:
    return [
        {**row, "citation_ids": fact["citation_ids"]}
        for row in s.records[key][field]
        if (fact := s.fact(key, f"/{field}/{row['key']}", minimum=minimum))
        and (
            not row.get("observed_on") or row["observed_on"] <= s.now.date().isoformat()
        )
    ]


class Views:
    def __init__(self, s: Snapshot) -> None:
        self.s = s

    def brand(self, key: str) -> dict:
        s = self.s
        data = s.records[key]
        categories = {
            name: fact
            for name in data["categories"]
            if (fact := s.fact(key, f"/categories/{name}"))
        }
        editable = {
            name: data[name]
            if f"/{name}" not in s.declared[key] or s.fact(key, f"/{name}")
            else None
            for name in ("tier", "price_band_cny")
        }
        refs = [
            s.fact(key, f"/{name}")
            for name in ("identity", "name_zh", "country", *editable)
        ]
        return {
            "id": key,
            "name": data["name"],
            **editable,
            **s.visible_fields(key, {"name_zh": "/name_zh", "country": "/country"}),
            "top_style_tags": top_tags(data),
            "scene_tags": data["scene_tags"],
            "categories": list(categories),
            "citation_ids": citation_ids(
                [ref for ref in refs if ref] + list(categories.values())
            ),
        }

    def event(self, key: str) -> dict:
        s = self.s
        data = s.records[key]
        parent = (
            s.ref(data["parent_event_id"]) if s.fact(key, "/parent_event_id") else None
        )
        people = [
            s.ref(pid)
            for pid in data["people"]
            if s.ref(pid) and s.fact(key, f"/people/{pid}")
        ]
        refs = {
            path: fact
            for path, fact in s.refs(key).items()
            if (path != "/parent_event_id" or parent)
            and (
                not path.startswith("/people/") or path[8:] in {p["id"] for p in people}
            )
        }
        return {
            "id": key,
            "name": data["name"],
            "event_type": data["event_type"],
            "aliases": aliases(data),
            **s.visible_fields(
                key,
                {
                    "date_start": "/timing",
                    "date_end": "/timing",
                    "city": "/location",
                    "country": "/location",
                    "venue": "/location",
                    "attendance_estimate": "/attendance_estimate",
                },
            ),
            "parent_event": parent,
            "people": people,
            "field_refs": refs,
        }

    def person(self, key: str) -> dict:
        s = self.s
        data = s.records[key]
        return {
            "id": key,
            "entity_kind": data["entity_kind"],
            "name": data["name"],
            **s.visible_fields(key, {"name_zh": "/name_zh"}),
            "group": s.ref(data["group_id"]) if s.fact(key, "/group_id") else None,
            "look_count": sum(look["person_id"] == key for look in self.looks.values()),
            "top_style_tags": top_tags(data),
        }

    def brand_links(self, key: str) -> list[dict]:
        s = self.s
        links = []
        for row in s.records[key]["brand_links"]:
            brand = s.ref(row["brand_id"])
            path = f"/brand_links/{row['brand_id']}/{row['relation']}"
            if not brand or not (fact := s.fact(key, path, minimum=2)):
                continue
            if (
                row["relation"] == "frequent"
                and len(self.worn(key, row["brand_id"])) < 2
            ):
                continue
            links.append(
                {
                    "brand": brand,
                    "relation": row["relation"],
                    "citation_ids": fact["citation_ids"],
                }
            )
        return links

    def items(self, key: str) -> list[dict]:
        s = self.s
        result = []
        for item in s.records[key]["items"]:
            prefix = f"/items/{item['local_id']}"
            refs = {}
            for field in Appearance:
                if item[field] and (
                    fact := s.fact(key, f"{prefix}/{field}", f"{prefix}/appearance")
                ):
                    refs[field] = fact
            if not {"category", "subcategory"} <= refs.keys():
                continue
            brand = (
                s.ref(item["brand_id"])
                if s.fact(key, f"{prefix}/brand_id", minimum=2)
                else None
            )
            for field, path in (
                ("brand", "brand_id"),
                ("product_name", "product_name"),
                ("price", "price"),
                ("offer", "offer"),
            ):
                if fact := s.fact(key, f"{prefix}/{path}", minimum=2):
                    refs[field] = fact
            if not brand:
                refs.pop("brand", None)
            if (
                item["price"]
                and item["price"]["observed_on"] > s.now.date().isoformat()
            ):
                refs.pop("price", None)
            if (
                item["availability_observed_on"]
                and item["availability_observed_on"] > s.now.date().isoformat()
            ):
                refs.pop("offer", None)
            color = item["color"] if "color" in refs else None
            result.append(
                {
                    "id": f"item:{key[5:]}/{item['local_id']}",
                    "category": item["category"],
                    "subcategory": item["subcategory"],
                    "color": color,
                    "color_hex": color_hex(color),
                    "material": item["material"] if "material" in refs else None,
                    "silhouette": item["silhouette"] if "silhouette" in refs else None,
                    "details": item["details"] if "details" in refs else [],
                    "brand": brand,
                    "product_name": item["product_name"]
                    if "product_name" in refs
                    else None,
                    "price": item["price"] if "price" in refs else None,
                    "availability": item["availability"]
                    if "offer" in refs
                    else "unknown",
                    **{
                        field: item[field] if "offer" in refs else None
                        for field in (
                            "availability_observed_on",
                            "offer_relation",
                            "offer_url",
                        )
                    },
                    "confidence": item["confidence"],
                    "field_refs": refs,
                }
            )
        return result

    @cached_property
    def look_items(self) -> dict[str, list[dict]]:
        return {key: self.items(key) for key in self.s.of("look")}

    @cached_property
    def looks(self) -> dict[str, dict]:
        s = self.s
        result = {}
        for key, items in self.look_items.items():
            data = s.records[key]
            if not items or (data["date"] and data["date"] > s.now.date().isoformat()):
                continue
            person = s.ref(data["person_id"])
            event = s.ref(data["event_id"])
            identity = s.fact(key, "/identity")
            image = s.fact(key, "/image")
            if image and not any(
                s.citations[cid]["source_id"] == data["image_source_id"]
                for cid in image["citation_ids"]
            ):
                image = None
            swatches: dict[str, dict] = {}
            brands = {}
            for item in items:
                if hex_value := item["color_hex"]:
                    swatch = swatches.setdefault(
                        hex_value,
                        {
                            "hex": hex_value,
                            "label": item["color"],
                            "weight": 0.0,
                        },
                    )
                    swatch["weight"] = round(
                        swatch["weight"] + WEIGHT[item["category"]], 4
                    )
                if brand := item["brand"]:
                    brands[brand["id"]] = brand
            result[key] = {
                "id": key,
                "title": data["title"],
                "person_id": person["id"],
                "person_label": person["label"],
                "event_id": event["id"] if event else None,
                "event_label": event["label"] if event else None,
                "date": data["date"],
                "scene": data["scene"],
                "style_tags": data["style_tags"],
                "verification": min(
                    (identity["grade"], data["verification"]), key=GRADES.__getitem__
                ),
                "image_url": data["image_url"] if image else None,
                "swatches": sorted(swatches.values(), key=lambda row: -row["weight"]),
                "brands": list(brands.values()),
                "citation_ids": citation_ids(
                    [
                        identity,
                        image,
                        s.fact(person["id"], "/identity"),
                        s.fact(event["id"], "/identity") if event else None,
                        [s.fact(brand_id, "/identity") for brand_id in brands],
                        items,
                    ]
                ),
            }
        return dict(
            sorted(
                sorted(result.items(), key=lambda row: row[0]),
                key=lambda row: row[1]["date"] or "",
                reverse=True,
            )
        )

    def worn(self, person_id: str, brand_id: str) -> list[dict]:
        return [
            look
            for look in self.looks.values()
            if look["person_id"] == person_id
            and any(brand["id"] == brand_id for brand in look["brands"])
        ]

    def worn_evidence(self, looks: list[dict], brand_id: str) -> list[str]:
        return citation_ids(
            [
                item["field_refs"]["brand"]
                for look in looks
                for item in self.look_items[look["id"]]
                if item["brand"] and item["brand"]["id"] == brand_id
            ]
        )

    def topic(self, key: str, *, include_brand_citations: bool = True) -> dict:
        data = self.s.records[key]
        signals = evidence_rows(self.s, key, "signals", minimum=2)
        brand_refs = (
            [self.s.fact(bid, "/identity") for bid in data["related_brands"]]
            if include_brand_citations
            else []
        )
        return {
            "id": key,
            **{
                field: data[field]
                for field in (
                    "name",
                    "topic_kind",
                    "season",
                    "summary",
                    "style_tags",
                )
            },
            "related_brands": [
                ref for bid in data["related_brands"] if (ref := self.s.ref(bid))
            ],
            "signals": signals,
            "citation_ids": citation_ids(
                [
                    self.s.fact(key, "/identity"),
                    signals,
                    brand_refs,
                ]
            ),
        }

    def topic_looks(self, key: str) -> list[dict]:
        topic = self.s.records[key]
        return [
            look
            for look in self.looks.values()
            if any(
                matches_topic_item(topic, item) for item in self.look_items[look["id"]]
            )
        ]

    def look_detail(self, key: str) -> dict:
        s = self.s
        look = self.looks[key]
        return {
            "look": look,
            "person": s.ref(look["person_id"]),
            "event": self.event(look["event_id"]) if look["event_id"] else None,
            "items": self.look_items[key],
            "styling_notes": evidence_rows(s, key, "styling_notes"),
            "metrics": [
                {field: value for field, value in row.items() if field != "scope"}
                for row in evidence_rows(s, key, "metrics")
            ],
        }

    def brand_people(self, key: str) -> list[dict]:
        rows = {}
        for pid in self.s.of("person", "group"):
            for link in self.brand_links(pid):
                if link["brand"]["id"] == key:
                    rows[pid, link["relation"]] = {
                        "person": self.s.ref(pid),
                        "relation": link["relation"],
                        "citation_ids": link["citation_ids"],
                    }
        people_with_links = {pid for pid, _ in rows}
        for pid in self.s.of("person"):
            if pid not in people_with_links and (looks := self.worn(pid, key)):
                rows[pid, "worn"] = {
                    "person": self.s.ref(pid),
                    "relation": "worn",
                    "citation_ids": self.worn_evidence(looks, key),
                }
        return list(rows.values())[:12]
