import base64
import binascii
import json
from collections import Counter
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from app.db import DB
from app.errors import AppError
from app.kb.dupes import alternatives, neighbors
from app.kb.projection import Snapshot, aliases, citation_ids
from app.kb.search import names, suggest
from app.kb.storage import begin_read, digest
from app.kb.taxonomy import Category, EntityKind, SceneKey, StyleAxis, normalize
from app.kb.trends import trends
from app.kb.views import Views, evidence_rows, hot_queries
from app.kb.wear import wear_it

router = APIRouter()
Limit = Annotated[int, Query(ge=1, le=50)]
QueryText = Annotated[str, Query(min_length=1, max_length=80)]


def read_views(db: DB) -> Views:
    begin_read(db)
    return Views(Snapshot(db))


KB = Annotated[Views, Depends(read_views)]


def page(
    v: Views,
    rows: list[dict],
    limit: int,
    cursor: str | None,
    scope: object,
    **extra: object,
) -> dict:
    signature = digest(scope)[:20]
    start = 0
    if cursor:
        try:
            version, scope_key, last = json.loads(base64.urlsafe_b64decode(cursor))
            if (
                scope_key != signature
                or type(version) is not int
                or not isinstance(last, str)
            ):
                raise ValueError
            if version != v.s.epoch:
                raise AppError(409, "stale_cursor", "资料已更新，请从第一页刷新。")
            start = next(i + 1 for i, row in enumerate(rows) if row["id"] == last)
        except (
            ValueError,
            TypeError,
            StopIteration,
            binascii.Error,
            UnicodeError,
        ) as exc:
            raise AppError(422, "invalid_cursor", "分页标识无效。") from exc
    selected = rows[start : start + limit]
    next_cursor = None
    if start + limit < len(rows):
        payload = json.dumps([v.s.epoch, signature, selected[-1]["id"]]).encode("utf-8")
        next_cursor = base64.urlsafe_b64encode(payload).decode("ascii")
    return v.s.envelope(data=selected, next_cursor=next_cursor, **extra)


def brand_list(v: Views) -> list[dict]:
    return sorted(
        (v.brand(key) for key in v.s.of("brand")),
        key=lambda row: (normalize(row["name"]), row["id"]),
    )


@router.get("/feed")
def feed(v: KB) -> dict:
    trending = trends(v, "7d")
    looks = list(v.looks.values())[:12]
    people = sorted(
        (v.person(key) for key in v.s.of("person", "group")),
        key=lambda row: (-row["look_count"], normalize(row["name"]), row["id"]),
    )
    brand_mentions = Counter(
        brand["id"] for look in v.looks.values() for brand in look["brands"]
    )
    brands = sorted(brand_list(v), key=lambda row: -brand_mentions[row["id"]])
    return v.s.envelope(
        hot_queries=hot_queries(),
        hero=looks[0] if looks else None,
        looks=looks,
        topics=[v.topic(key) for key in v.s.of("topic")][:8],
        people=[
            row for row in people if row["look_count"] or row["entity_kind"] != "group"
        ][:8],
        brands=brands[:12],
        trends={
            "coverage": trending["coverage"]["status"],
            "cards": trending["data"][:8],
        },
    )


@router.get("/trends")
def list_trends(
    v: KB,
    window: Literal["7d", "30d"] = "7d",
    kind: Literal["item", "brand", "look", "person", "event"] | None = None,
    scene: SceneKey | None = None,
    cursor: str | None = None,
    limit: Limit = 20,
) -> dict:
    result = trends(v, window, kind, scene)
    rows = result.pop("data")
    return page(
        v,
        rows,
        limit,
        cursor,
        ["trends", window, kind, scene, result["window"]],
        **result,
    )


@router.get("/brands")
def list_brands(
    v: KB,
    q: QueryText | None = None,
    tier: Annotated[int, Query(ge=1, le=5)] | None = None,
    scene: SceneKey | None = None,
    category: Category | None = None,
    style_tag: StyleAxis | None = None,
    country: Annotated[str, Query(pattern=r"^[A-Z]{2}$")] | None = None,
    cursor: str | None = None,
    limit: Limit = 20,
) -> dict:
    needle = normalize(q) if q else ""
    results = []
    for row in brand_list(v):
        if (
            (tier and row["tier"] != tier)
            or (scene and scene not in row["scene_tags"])
            or (category and category not in row["categories"])
            or (style_tag and not v.s.records[row["id"]]["style_vec"].get(style_tag, 0))
            or (country and row["country"] != country)
        ):
            continue
        aliases_norm = [normalize(value) for value in names(v, row["id"])]
        if needle and not any(needle in alias for alias in aliases_norm):
            continue
        rank = (
            0
            if needle in aliases_norm
            else 1
            if any(alias.startswith(needle) for alias in aliases_norm)
            else 2
        )
        results.append((rank, row))
    results.sort(key=lambda row: row[0])
    return page(
        v,
        [row for _, row in results],
        limit,
        cursor,
        [
            "brands",
            needle,
            tier,
            scene,
            category,
            style_tag,
            country,
        ],
    )


@router.get("/brands/{id}")
def brand_detail(v: KB, id: str) -> dict:
    key = v.s.get(id, "brand")
    data = v.s.records[key]
    profile = {
        **v.brand(key),
        **{
            name: data[name]
            for name in (
                "aliases",
                "style_vec",
                "palette",
                "blurb",
                "gender_focus",
                "fit_profile",
                "buy_difficulty_cn",
                "search_keywords_cn",
            )
        },
    }
    profile["signature_items"] = [
        row
        for row in data["signature_items"]
        if f"/signature_items/{row['key']}" not in v.s.declared[key]
        or v.s.fact(key, f"/signature_items/{row['key']}")
    ]
    profile["channels_cn"] = [
        {field: value for field, value in row.items() if field != "citation_ids"}
        for row in evidence_rows(v.s, key, "channels_cn", minimum=2)
    ]
    profile["field_refs"] = v.s.refs(key)
    return v.s.envelope(
        brand=profile,
        peers=neighbors(v, key),
        dupe_brands=neighbors(v, key, budget=True),
        people=v.brand_people(key),
        look_samples=[
            look
            for look in v.looks.values()
            if any(ref["id"] == key for ref in look["brands"])
        ][:12],
        topics=[
            v.topic(tid)
            for tid in v.s.of("topic")
            if key in v.s.records[tid]["related_brands"]
        ][:12],
    )


@router.get("/kb/people")
def list_people(v: KB, limit: Limit = 20, cursor: str | None = None) -> dict:
    rows = sorted(
        (v.person(key) for key in v.s.of("person", "group")),
        key=lambda row: (
            normalize(row["name"]),
            row["id"],
        ),
    )
    result = page(v, rows, limit, cursor, ["people"])
    result["citations"] = v.s.resolve(
        citation_ids(
            [
                [
                    v.s.fact(row["id"], path)
                    for path in ("/identity", "/name_zh", "/group_id")
                ]
                for row in result["data"]
            ]
        )
    )
    return result


@router.get("/people/{id}")
def person_detail(v: KB, id: str) -> dict:
    s = v.s
    key = s.get(id, "person", "group")
    person = v.person(key)
    for field in ("look_count", "top_style_tags"):
        del person[field]
    person.update(
        aliases=aliases(s.records[key]),
        **s.visible_fields(key, {"role": "/role"}),
        style_vec=s.records[key]["style_vec"],
        brand_links=v.brand_links(key),
        citation_ids=citation_ids(
            [
                s.fact(key, path)
                for path in (
                    "/identity",
                    "/name_zh",
                    "/group_id",
                    "/role",
                )
            ]
        ),
    )
    members = [
        s.ref(pid)
        for pid in s.of("person")
        if (s.records[pid]["group_id"] == key and s.fact(pid, "/group_id"))
    ]
    subjects = {key, *(member["id"] for member in members)}
    looks = [look for look in v.looks.values() if look["person_id"] in subjects]
    event_ids = {look["event_id"] for look in looks}
    events = [v.event(eid) for eid in s.of("event")]
    events = [
        event
        for event in events
        if event["id"] in event_ids
        or subjects.intersection(ref["id"] for ref in event["people"])
    ]
    events.sort(key=lambda event: event["date_start"] or "", reverse=True)
    brands = []
    for bid in sorted({ref["id"] for look in looks for ref in look["brands"]}):
        worn = [
            look for look in looks if any(ref["id"] == bid for ref in look["brands"])
        ]
        brands.append(
            {
                "brand": s.ref(bid),
                "look_count": len(worn),
                "citation_ids": v.worn_evidence(worn, bid),
            }
        )
    brands.sort(key=lambda brand: -brand["look_count"])
    result = s.envelope(
        person=person,
        members=members,
        worn_brands=brands,
        recent_looks=looks[:12],
        recent_events=events[:12],
    )
    ids = citation_ids(
        [
            s.fact(member["id"], path)
            for member in members
            for path in ("/identity", "/group_id")
        ]
    )
    result["citations"] = s.resolve([row["id"] for row in result["citations"]] + ids)
    return result


@router.get("/kb/events/{id}")
def event_detail(v: KB, id: str) -> dict:
    key = v.s.get(id, "event")
    children = [
        v.event(eid)
        for eid in v.s.of("event")
        if v.s.records[eid]["parent_event_id"] == key
        and v.s.fact(eid, "/parent_event_id")
    ]
    children.sort(key=lambda row: (row["date_start"] or "9999", row["id"]))
    return v.s.envelope(
        event=v.event(key),
        child_events=children,
        recent_looks=[row for row in v.looks.values() if row["event_id"] == key][:12],
    )


@router.get("/kb/looks")
def list_looks(
    v: KB,
    person_id: str | None = None,
    event_id: str | None = None,
    brand_id: str | None = None,
    topic_id: str | None = None,
    cursor: str | None = None,
    limit: Limit = 20,
) -> dict:
    def canonical(value: str | None, prefix: str) -> str | None:
        return f"{prefix}:{value}" if value and ":" not in value else value

    person_id, event_id, brand_id, topic_id = (
        canonical(value, prefix)
        for value, prefix in (
            (person_id, "person"),
            (event_id, "event"),
            (brand_id, "brand"),
            (topic_id, "topic"),
        )
    )
    topic_looks = (
        {row["id"] for row in v.topic_looks(topic_id)}
        if topic_id in v.s.records
        else set()
    )
    rows = [
        row
        for row in v.looks.values()
        if (not person_id or row["person_id"] == person_id)
        and (not event_id or row["event_id"] == event_id)
        and (not brand_id or any(brand["id"] == brand_id for brand in row["brands"]))
        and (not topic_id or row["id"] in topic_looks)
    ]
    return page(
        v, rows, limit, cursor, ["looks", person_id, event_id, brand_id, topic_id]
    )


@router.get("/kb/looks/{id}")
def look_detail(v: KB, id: str) -> dict:
    key = v.s.get(id, "look")
    if key not in v.looks:
        raise AppError(404, "not_found", "暂无可查看的造型。")
    detail = v.look_detail(key)
    wear = wear_it("commute", look=detail["look"], items=detail["items"])
    return v.s.envelope(
        **detail,
        dupes=[
            {
                "item_id": item["id"],
                "alternatives": alternatives(
                    v, item, style_tags=detail["look"]["style_tags"]
                ),
            }
            for item in detail["items"]
        ],
        wear_it={field: wear[field] for field in ("scene", "steps")},
    )


@router.get("/kb/topics")
def list_topics(v: KB, limit: Limit = 20, cursor: str | None = None) -> dict:
    return page(v, [v.topic(key) for key in v.s.of("topic")], limit, cursor, ["topics"])


@router.get("/kb/topics/{id}")
def topic_detail(v: KB, id: str) -> dict:
    key = v.s.get(id, "topic")
    data = v.s.records[key]
    return v.s.envelope(
        topic=v.topic(key),
        how_to=data["how_to"],
        key_items=data["key_items"],
        looks=v.topic_looks(key)[:6],
        brands=[v.brand(bid) for bid in data["related_brands"] if v.s.ref(bid)],
    )


@router.get("/search")
def search(
    v: KB,
    q: QueryText,
    kind: EntityKind | None = None,
    limit: Annotated[int, Query(ge=1, le=12)] = 8,
) -> dict:
    return v.s.envelope(data=suggest(v, q, kind, limit))
