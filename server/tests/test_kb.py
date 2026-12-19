import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Base, connect
from app.kb.appearance import matches_topic_item
from app.kb.ingest import ingest
from app.kb.retrieval import NAMED_EVENT_HINT
from app.kb.schemas import parse_record
from app.kb.storage import publish, serialize_write, stamp
from app.kb.tables import RevisionRow, SourceRow
from app.kb.takedown import takedown

FIXTURES = Path(__file__).parent / "fixtures" / "kb"
SEOUL = "event:aerlo-synk-winterlight-seoul-2026"
LOOK = "look:norima-aerlo-6th-fan-meeting-20261128-santa"
BRAND = "brand:fable-atelier"
AS_OF = datetime(2026, 12, 8, 10, tzinfo=UTC)


def fixture_row(key: str, filename: str = "seoul.jsonl") -> dict:
    return next(
        row
        for line in (FIXTURES / filename).read_text().splitlines()
        if (row := json.loads(line))["id"] == key
    )


def approve_rows(client, path: Path, *rows: dict) -> None:
    path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows))
    with Session(client.app.state.engine) as db:
        serialize_write(db)
        report = ingest(db, [path], approve=True)
        assert not report["errors"], report
        db.commit()


def ask_blocks(client, query: str, **options) -> list[dict]:
    response = client.post("/api/ask", json={"query": query, **options})
    assert response.status_code == 200, response.text
    return response.json()["blocks"]


@pytest.fixture
def seeded(client, monkeypatch):
    monkeypatch.setattr("app.kb.projection.utc_now", lambda: AS_OF)
    with Session(client.app.state.engine) as db:
        serialize_write(db)
        report = ingest(db, [FIXTURES / "seoul.jsonl"], kind="manual")
        assert not report["errors"] and report["queued"] == 7
        db.commit()
    assert client.get("/api/kb/looks").json()["data"] == []
    with Session(client.app.state.engine) as db:
        serialize_write(db)
        revisions = list(db.scalars(select(RevisionRow)))
        publish(db, revisions, reviewer="test", now=stamp(AS_OF))
        db.commit()
    return client


def test_strict_records():
    rows = (FIXTURES / "seoul.jsonl").read_bytes().splitlines()
    for raw in rows:
        parse_record(raw)
    bad = [
        rows[0].replace(b'"schema_version":1', b'"schema_version":true'),
        rows[0].replace(
            b'"schema_version":1', b'"schema_version":1,"schema_version":1'
        ),
        rows[-1].replace(b'"amount_minor":170000', b'"amount_minor":"170000"'),
        rows[-1].replace(b"/items/dress/price", b"/items/dress/price_"),
    ]
    for raw in bad:
        with pytest.raises(ValueError):
            parse_record(raw)


def test_read_routes_and_cursor(seeded):
    assert seeded.get("/api/feed").json()["hero"]["id"] == LOOK
    assert (
        seeded.get("/api/trends").json()["coverage"]["status"]
        == "insufficient_coverage"
    )
    assert (
        seeded.get("/api/brands", params={"category": "onepiece"}).json()["data"][0][
            "id"
        ]
        == BRAND
    )
    assert (
        seeded.get("/api/brands/brand%3Afable-atelier").json()["brand"]["id"] == BRAND
    )
    assert seeded.get("/api/brands/fable-atelier").status_code == 200
    assert seeded.get("/api/people/aerlo").json()["members"][0]["id"] == "person:norima"
    assert (
        seeded.get("/api/people/person%3Anorima").json()["person"]["name"] == "Norima"
    )
    assert seeded.get(f"/api/kb/events/{SEOUL}").json()["recent_looks"] == []
    assert seeded.get("/api/kb/topics").json()["data"] == []
    assert seeded.get("/api/kb/topics/no-record").status_code == 404
    assert (
        seeded.get("/api/search", params={"q": "安知白"}).json()["data"][0]["href"]
        == "/people/norima"
    )
    page = seeded.get("/api/kb/people?limit=1").json()
    assert len(page["data"]) == 1 and page["next_cursor"]
    response = seeded.get(
        "/api/kb/people", params={"limit": 1, "cursor": page["next_cursor"]}
    )
    assert len(response.json()["data"]) == 1 and response.json()["next_cursor"] is None
    detail = seeded.get(f"/api/kb/looks/{LOOK.split(':')[1]}").json()
    assert [(row["label"], row["weight"]) for row in detail["look"]["swatches"]] == [
        ("红色", 0.55),
        ("黑色", 0.12),
    ]
    assert detail["items"][0]["color_hex"] == "#AB272E"
    assert detail["look"]["brands"][0]["id"] == BRAND
    assert detail["dupes"][0]["alternatives"] and detail["wear_it"]["steps"]
    assert seeded.get("/api/kb/looks", params={"event_id": SEOUL}).json()["data"] == []


def test_takedown_read_filter_and_stale_cursor(seeded):
    cursor = seeded.get("/api/kb/people?limit=1").json()["next_cursor"]
    with Session(seeded.app.state.engine) as db:
        serialize_write(db)
        takedown(
            db, "source:study-paper-norima-santa-20261208", reason="test", actor="test"
        )
        db.commit()
    detail = seeded.get(f"/api/kb/looks/{LOOK}").json()
    assert detail["look"]["brands"] == []
    assert len(detail["items"]) == 1 and detail["items"][0]["category"] == "shoes"
    assert detail["metrics"] == []
    assert seeded.get("/api/brands/fable-atelier").status_code == 404
    assert seeded.get("/api/kb/people", params={"cursor": cursor}).status_code == 409
    with Session(seeded.app.state.engine) as db:
        serialize_write(db)
        takedown(
            db, "source:study-times-norima-santa-20261130", reason="test", actor="test"
        )
        db.commit()
    assert seeded.get(f"/api/kb/looks/{LOOK}").status_code == 404


def test_seed_skips_bad_rows_at_startup(tmp_path, monkeypatch, caplog):
    from fastapi.testclient import TestClient

    from app.main import app

    seed_path = tmp_path / "input"
    seed_path.mkdir()
    (seed_path / "demo.jsonl").write_bytes(
        b"bad row\n" + (FIXTURES / "seoul.jsonl").read_bytes()
    )
    monkeypatch.setattr("app.kb.ingest.SEED_DIR", seed_path)
    monkeypatch.setattr("app.kb.projection.utc_now", lambda: AS_OF)
    monkeypatch.setattr("app.main.VAR", tmp_path)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'seed.db'}")
    with TestClient(app) as client:
        assert client.get("/api/feed").json()["hero"]["id"] == LOOK
    assert "demo.jsonl:1 invalid_record" in caplog.text


def test_seed_dry_run_reports_file_line_and_path_without_writing(tmp_path):
    path = tmp_path / "seed.jsonl"
    bad = fixture_row(LOOK)
    bad["id"] = "look:bad-seed-row"
    bad["data"]["evidence"] = [
        row for row in bad["data"]["evidence"] if row["path"] != "/items/dress/offer"
    ]
    path.write_bytes(
        (FIXTURES / "seoul.jsonl").read_bytes() + b"\n" + json.dumps(bad).encode()
    )
    engine = connect("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        report = ingest(db, [path], approve=True, dry_run=True)
        assert report["normalized"] == 16 and report["batch_id"] is None
        assert report["errors"] == [
            {
                "file": "seed.jsonl",
                "line": 18,
                "code": "invalid_evidence",
                "path": "/items/dress/offer",
            }
        ]
        assert db.scalar(select(SourceRow)) is None
        assert db.scalar(select(RevisionRow)) is None


@pytest.mark.parametrize(
    ("query", "named_event"),
    [
        ("安知白这场穿的什么", False),
        ("Norima 那场的裙子", False),
        ("安知白哪场穿了裙子", False),
        ("回顾每场造型", False),
        ("回顾全场造型", False),
        ("看看本场造型", False),
        ("安知白上场的裙子", False),
        ("模特下场后的造型", False),
        ("同一场穿了什么", False),
        ("Miu Miu 首次登场", False),
        ("出场造型", False),
        ("首次出场造型", False),
        ("模特入场造型", False),
        ("模特退场造型", False),
        ("Miu Miu 适合什么场合", False),
        ("机场穿搭", False),
        ("品牌官方网站", False),
        ("首尔场", True),
        ("Norima 东京场的造型", True),
        ("上海站", True),
        ("哪个场次穿了裙子", True),
    ],
)
def test_named_event_hint(query: str, named_event: bool):
    assert bool(NAMED_EVENT_HINT.search(query)) is named_event


@pytest.mark.parametrize("reference", ["这场", "那场", "同一场"])
def test_ask_event_reference_inherits_thread_event(seeded, reference: str):
    first = seeded.post(
        "/api/ask", json={"query": "aerlo 第四次世界巡演首尔场安知白的穿搭"}
    )
    assert first.status_code == 200, first.text
    blocks = ask_blocks(seeded, f"{reference}穿了什么", thread_id=first.json()["thread_id"])
    note = next(row for row in blocks if row["type"] == "status_note")
    assert note["scope"]["event_id"] == SEOUL


def test_ask_seoul_gold_and_thread(seeded):
    from uuid import uuid4

    query = "aerlo 第四次世界巡演首尔场安知白的穿搭"
    token = str(uuid4())
    response = seeded.post("/api/ask", json={"query": query, "client_turn_id": token})
    assert response.status_code == 200, response.text
    answer = response.json()
    blocks = answer["blocks"]
    assert blocks[0]["type"] == "entity_card"
    assert [(row["entity"]["id"], row["role"]) for row in blocks[0]["entities"]][
        :2
    ] == [
        ("person:norima", "subject"),
        (SEOUL, "requested_event"),
    ]
    assert (
        blocks[1]["code"] == "no_exact_evidence"
        and blocks[1]["scope"]["event_id"] == SEOUL
    )
    assert BRAND not in str(blocks[:2]) and "FABLE" not in str(blocks[:2])
    assert blocks[1]["message"] == (
        "当前库内暂无 SYNK : WINTERLIGHT 首尔场可核实的服装品牌来源。"
        "以下是同人物近期有来源的造型。"
    )
    related = next(block for block in blocks if block["type"] == "look_breakdown")
    assert related["match"] == "related" and related["look"]["id"] == LOOK
    assert related["look"]["event_id"] != SEOUL
    assert related["items"][0]["brand"]["id"] == BRAND
    summary = next(block for block in blocks if block["type"] == "summary")
    example = summary["text"]
    assert "首尔场" not in example and "另有记录显示" not in example
    assert "11 月 28 日，Norima 在 aerlo 出道六周年见面会" in example
    assert "红色丝绒露肩短连衣裙" in example
    assert (
        "品牌为 FABLE Atelier（媒体报道）" in example
        and "官方复刻款开放预售" in example
    )
    refs = {
        (scope["entity_id"], scope["path"])
        for citation in blocks[-1]["items"]
        if citation["id"] in summary["citation_ids"]
        for scope in citation["applies_to"]
    }
    assert refs >= {
        (LOOK, "/items/dress/appearance"),
        (LOOK, "/items/dress/brand_id"),
        (LOOK, "/items/dress/offer"),
    }
    assert (SEOUL, "/timing") not in refs
    assert {"dupes", "wear_it", "follow_ups"} <= {block["type"] for block in blocks}
    assert blocks[-1]["type"] == "citations" and blocks[-1]["items"]
    budget_blocks = ask_blocks(seeded, query, profile={"budget_cny": 300})
    assert [row["type"] for row in budget_blocks[:5]] == [
        "entity_card", "status_note", "summary", "dupes", "look_breakdown"
    ]
    assert (
        seeded.post("/api/ask", json={"query": query, "client_turn_id": token}).json()
        == answer
    )
    assert (
        seeded.post(
            "/api/ask", json={"query": "换个话题", "client_turn_id": token}
        ).status_code
        == 409
    )
    thread = f"/api/ask/threads/{answer['thread_id']}"
    assert len(seeded.get(thread).json()["turns"]) == 1
    assert (
        seeded.get(thread, headers={"X-WeMuse-Session": str(uuid4())}).status_code
        == 404
    )
    follow = seeded.post(
        "/api/ask",
        json={
            "query": "这套见面会的穿搭，300 元以内",
            "thread_id": answer["thread_id"],
        },
    ).json()
    related_now = next(
        block for block in follow["blocks"] if block["type"] == "look_breakdown"
    )
    assert related_now["match"] == "exact"
    exact_summary = next(row for row in follow["blocks"] if row["type"] == "summary")
    assert (
        "Norima 在 aerlo" in exact_summary["text"]
        and "首尔" not in exact_summary["text"]
    )
    assert any(
        "300 元" in option["reason"]
        for block in follow["blocks"]
        if block["type"] == "dupes"
        for option in block["alternatives"]
    )
    assert seeded.delete(thread).status_code == 204
    assert seeded.get(thread).status_code == 404


def test_ask_rules_scene_unknown_and_lexical(seeded):
    from app.kb.projection import Snapshot
    from app.kb.retrieval import lexical
    from app.kb.views import Views

    reply = seeded.post("/api/ask", json={"query": "演唱会穿什么"})
    assert reply.status_code == 200, reply.text
    scene = next(
        block for block in reply.json()["blocks"] if block["type"] == "wear_it"
    )
    assert scene["scene"] == "concert" and scene["steps"]
    unknown = seeded.post("/api/ask", json={"query": "白鹿昨天机场大衣"}).json()[
        "blocks"
    ]
    assert (
        next(row for row in unknown if row["type"] == "status_note")["code"]
        == "no_exact_evidence"
    )
    assert "look_breakdown" not in [row["type"] for row in unknown]
    brand = seeded.post(
        "/api/ask", json={"query": "FABLE Atelier 什么风格，平替有哪些"}
    ).json()
    assert (
        next(row for row in brand["blocks"] if row["type"] == "brand_profile")["brand"][
            "id"
        ]
        == BRAND
    )
    with Session(seeded.app.state.engine) as db:
        views = Views(Snapshot(db, AS_OF))
        assert LOOK in lexical(db, views, {LOOK}, ["丝绒"])
        assert LOOK in lexical(db, views, {LOOK}, ["六周年见面会"])
        assert lexical(db, views, {SEOUL}, ["丝绒"]) == {}


def test_ask_alias_fuzzy_scope_and_takedown(seeded):
    from app.kb.projection import Snapshot
    from app.kb.retrieval import resolve
    from app.kb.views import Views

    with Session(seeded.app.state.engine) as db:
        v = Views(Snapshot(db, AS_OF))
        assert "person:norima" in resolve(v, "노리마").matches
        assert "person:norima" in resolve(v, "aerlo 安知柏").matches
        assert "person:norima" in resolve(v, "安知柏").ambiguities
        assert SEOUL in resolve(v, "首尔场").ambiguities
    response = seeded.post(
        "/api/ask", json={"query": "aerlo 第四次世界巡演首尔场安知白的穿搭"}
    )
    assert response.status_code == 200, response.text
    thread = f"/api/ask/threads/{response.json()['thread_id']}"
    with Session(seeded.app.state.engine) as db:
        serialize_write(db)
        takedown(
            db, "source:study-paper-norima-santa-20261208", reason="test", actor="test"
        )
        db.commit()
    history = seeded.get(thread).json()
    assert "FABLE" not in str(history)
    assert BRAND not in str(history)


def test_entity_card_limits_aliases_without_changing_matching(seeded, tmp_path):
    person = fixture_row("person:norima")
    person["data"]["aliases"].extend(
        [
            {"value": "安知柏", "lang": "zh", "kind": "typo"},
            {
                "value": "卡琳娜",
                "lang": "zh",
                "kind": "translation",
                "requires_context": True,
            },
            {"value": "KRN", "lang": "en", "kind": "abbrev"},
            {"value": "小安", "lang": "zh", "kind": "nickname"},
        ]
    )
    approve_rows(seeded, tmp_path / "person.jsonl", person)
    for alias in ("安姐", "安知柏"):
        blocks = ask_blocks(seeded, f"aerlo {alias}的穿搭")
        subject = blocks[0]["entities"][0]
        assert subject["entity"]["label"] == "Norima"
        assert subject["match"] == "contextual"
        assert subject["aliases"] == ["安知白", "노리마", "안지백", "An Jibaek"]


def test_brand_topic_and_scene_context(seeded):
    with Session(seeded.app.state.engine) as db:
        serialize_write(db)
        report = ingest(
            db, [FIXTURES / "editorial.jsonl"], kind="editorial", approve=True
        )
        assert not report["errors"]
        db.commit()
    brand = seeded.post(
        "/api/ask", json={"query": "Mori Loom 什么风格，平替有哪些"}
    ).json()
    profile = next(row for row in brand["blocks"] if row["type"] == "brand_profile")
    assert profile["brand"]["id"] == "brand:mori-loom"
    assert not profile["peers"]
    assert profile["dupe_brands"][0]["basis"] == "editorial_override"
    brand_summary = next(row for row in brand["blocks"] if row["type"] == "summary")
    assert "Mori Loom：T3" in brand_summary["text"]
    assert "短外套和直线版型" in profile["blurb"]
    assert "短外套和直线版型" not in brand_summary["text"]
    assert "更平价的替代有 Demo Atelier" in brand_summary["text"]
    assert brand_summary["citation_ids"]
    topic = seeded.post("/api/ask", json={"query": "巴恩风怎么穿"}).json()
    card = next(row for row in topic["blocks"] if row["type"] == "topic")
    assert card["topic"]["id"] == "topic:barn-jacket-2026aw"
    assert card["key_items"] and card["how_to"]
    topic_summary = next(row for row in topic["blocks"] if row["type"] == "summary")
    assert (
        "工装外套的领口和口袋" in topic_summary["text"]
        and topic_summary["citation_ids"]
    )
    scene = seeded.post("/api/ask", json={"query": "演唱会穿什么"}).json()
    assert all(row["type"] != "trend_context" for row in scene["blocks"])
    scene_summary = next(row for row in scene["blocks"] if row["type"] == "summary")
    assert "基础搭配" in scene_summary["text"] and "巴恩风" not in scene_summary["text"]


def test_topic_detail_limits_looks_to_material_and_shape_on_the_same_item(seeded, tmp_path):
    filename = "editorial.jsonl"
    source = fixture_row("source:editorial-test", filename)
    topic = fixture_row("topic:barn-jacket-2026aw", filename)
    topic["data"]["key_items"] = [
        {"key": "dress", "category": "onepiece", "subcategory": "mini_dress", "label": "丝绒短裙"}
    ]
    looks = [fixture_row(LOOK) for _ in range(7)]
    for index, look in enumerate(looks):
        look["id"] = f"look:velvet-dress-{index}"
    wrong = fixture_row(LOOK)
    wrong["data"]["items"][0]["material"] = "针织"
    wrong["data"]["items"][1]["material"] = "丝绒"
    wrong["data"]["style_tags"] = topic["data"]["style_tags"]
    approve_rows(seeded, tmp_path / "topic-looks.jsonl", source, topic, *looks, wrong)

    detail = seeded.get(f"/api/kb/topics/{topic['id']}").json()
    listing = seeded.get("/api/kb/looks", params={"topic_id": topic["id"]}).json()
    assert {row["id"] for row in listing["data"]} == {row["id"] for row in looks}
    assert detail["looks"] == listing["data"][:6]


def test_topic_name_can_match_an_item_keyword_in_details():
    topic = {"name": "芭蕾风与芭蕾鞋", "topic_kind": "style", "key_items": []}
    shoes = {"category": "shoes", "subcategory": "other", "material": None}
    assert matches_topic_item(topic, {**shoes, "details": ["绑带芭蕾鞋"]})
    assert not matches_topic_item(topic, {**shoes, "details": ["绑带高跟鞋"]})


def test_trend_context_checks_cosine_and_item_category(seeded, tmp_path):
    filename = "editorial.jsonl"
    source = fixture_row("source:editorial-test", filename)

    def topic(slug: str, styles: list[str], category_match: bool = False) -> dict:
        row = fixture_row("topic:barn-jacket-2026aw", filename)
        row["id"] = f"topic:{slug}"
        row["data"].update(name=slug, aliases=[], style_tags=styles)
        if category_match:
            row["data"]["key_items"][0].update(category="onepiece", subcategory="mini_dress")
        return row

    axes = ["stage_party", "minimal", "clean_fit", "preppy", "athleisure"]
    above = topic("strong-enough", axes)
    below = topic("weak-overlap", [*axes, "old_money"])
    approve_rows(seeded, tmp_path / "style-topics.jsonl", source, above, below)
    blocks = ask_blocks(seeded, "Norima 的穿搭")
    context = next(row for row in blocks if row["type"] == "trend_context")
    assert [row["id"] for row in context["cards"]] == [above["id"]]

    category = topic("dress-category", ["techwear"], category_match=True)
    approve_rows(seeded, tmp_path / "category-topic.jsonl", category)
    blocks = ask_blocks(seeded, "白鹿杭州机场穿的黑色连衣裙")
    context = next(row for row in blocks if row["type"] == "trend_context")
    assert [row["id"] for row in context["cards"]] == [category["id"]]


def test_brand_without_tier_shows_sourced_look_without_brand_neighbors(
    seeded, tmp_path
):
    brand = fixture_row(BRAND)
    brand["data"]["tier"] = None
    approve_rows(seeded, tmp_path / "untiered.jsonl", brand)

    blocks = ask_blocks(seeded, "FABLE Atelier 是什么风格，有什么平替")
    profile = next(row for row in blocks if row["type"] == "brand_profile")
    assert not profile["peers"] and not profile["dupe_brands"]
    looks = [row for row in blocks if row["type"] == "look_breakdown"]
    assert len(looks) == 1
    assert looks[0]["match"] == "related" and looks[0]["look"]["id"] == LOOK
    assert any(
        item["brand"]["id"] == BRAND for item in looks[0]["items"] if item["brand"]
    )
    assert looks[0]["citation_ids"]
    summary = next(row for row in blocks if row["type"] == "summary")
    assert summary["text"].startswith("FABLE Atelier")


def test_ambiguous_status_requires_multiple_entities(seeded, tmp_path):
    first = fixture_row("person:norima")
    first["data"]["aliases"].append({"value": "小卡", "lang": "zh", "kind": "nickname"})
    second = fixture_row("person:norima")
    second["id"] = "person:test-artist"
    second["data"].update(
        name="Test Artist",
        name_zh=None,
        aliases=[{"value": "小卡", "lang": "zh", "kind": "nickname"}],
    )
    second["data"]["evidence"] = [
        row for row in second["data"]["evidence"] if row["path"] != "/name_zh"
    ]
    approve_rows(seeded, tmp_path / "aliases.jsonl", first, second)
    blocks = ask_blocks(seeded, "小卡的穿搭")
    note = next(row for row in blocks if row["type"] == "status_note")
    assert note["code"] == "ambiguous"
    assert {row["id"] for row in note["candidates"]} == {first["id"], second["id"]}
    assert not any(row["type"] == "look_breakdown" for row in blocks)


def test_original_release_uses_reviewed_offer_on_ask_and_look_detail(seeded, tmp_path):
    query = "Norima 的穿搭"
    blocks = ask_blocks(seeded, query)
    options = next(row for row in blocks if row["type"] == "dupes")["alternatives"]
    release = options[0]
    assert (release["level"], release["kind"]) == ("exact", "original_release")
    assert sum(option["level"] == "exact" for option in options) == 1
    assert (
        release["brand"]["id"] == BRAND
        and release["label"] == "Santa Baby Velvet Red Dress"
    )
    assert (
        release["price"]["currency"] == "KRW" and release["availability"] == "preorder"
    )
    assert release["availability_observed_on"] == "2026-12-08"
    assert release["offer_relation"] == "official_reissue"
    assert release["url"] is None and release["product_id"] is None
    refs = {
        path["path"]
        for citation in blocks[-1]["items"]
        if citation["id"] in release["citation_ids"]
        for path in citation["applies_to"]
        if path["entity_id"] == LOOK
    }
    assert refs == {
        f"/items/dress/{field}"
        for field in ("brand_id", "offer", "price", "product_name")
    }
    detail = seeded.get(f"/api/kb/looks/{LOOK}").json()
    assert detail["dupes"][0]["alternatives"] == options
    assert all(
        option["level"] != "exact" for option in detail["dupes"][1]["alternatives"]
    )

    foreign_blocks = ask_blocks(seeded, query, profile={"budget_cny": 300})
    foreign = next(row for row in foreign_blocks if row["type"] == "dupes")[
        "alternatives"
    ][-1]
    assert foreign["level"] == "exact" and "人民币报价" in foreign["reason"]

    look = fixture_row(LOOK)
    dress = look["data"]["items"][0]
    dress["availability"] = "in_stock"
    dress["price"].update(currency="CNY", amount_minor=35000)
    approve_rows(seeded, tmp_path / "look.jsonl", look)
    for budget in (300, 350):
        blocks = ask_blocks(seeded, query, profile={"budget_cny": budget})
        options = next(row for row in blocks if row["type"] == "dupes")["alternatives"]
        release = options[-1 if budget == 300 else 0]
        assert (
            release["availability"] == "in_stock"
            and release["price"]["amount_minor"] == 35000
        )
        assert (release["reason"] == "超出预算，仅作价格参考") == (budget == 300)


@pytest.mark.parametrize(
    "availability, grade", [("preorder", "community"), ("sold_out", "reported")]
)
def test_original_release_requires_eligible_offer(
    seeded, tmp_path, availability, grade
):
    look = fixture_row(LOOK)
    look["data"]["items"][0]["availability"] = availability
    for evidence in look["data"]["evidence"]:
        if evidence["path"] == "/items/dress/offer":
            evidence["grade"] = grade
    approve_rows(seeded, tmp_path / "look.jsonl", look)
    blocks = ask_blocks(seeded, "Norima 的穿搭")
    options = next(row for row in blocks if row["type"] == "dupes")["alternatives"]
    assert all(row["level"] != "exact" for row in options)
    summary = next(row for row in blocks if row["type"] == "summary")
    assert "预售" not in summary["text"] and "在售" not in summary["text"]


def test_original_release_stays_bound_to_its_look_in_multi_look_answer(
    seeded, tmp_path
):
    second = fixture_row(LOOK)
    second["id"] = "look:norima-fan-meeting-day-two"
    second["data"].update(date="2026-11-29", title="Norima · 六周年见面会第二日造型")
    second["data"]["items"][0]["availability"] = "custom_only"
    approve_rows(seeded, tmp_path / "look.jsonl", second)

    blocks = ask_blocks(seeded, "aerlo 第四次世界巡演首尔场安知白的穿搭")
    looks = [row for row in blocks if row["type"] == "look_breakdown"]
    assert [row["look"]["id"] for row in looks] == [second["id"], LOOK]
    assert all(row["match"] == "related" for row in looks)
    releases = [
        row["look_id"]
        for row in blocks
        if row["type"] == "dupes"
        for option in row["alternatives"]
        if option["kind"] == "original_release"
    ]
    assert releases == [LOOK]


@pytest.mark.parametrize("target_tier", [3, None])
def test_dupes_use_look_style_tags_when_target_brand_vector_is_empty(
    seeded, tmp_path, target_tier
):
    target = fixture_row(BRAND)
    target["data"]["tier"] = target_tier

    def candidate(slug, tier, vector, category="onepiece"):
        row = fixture_row(BRAND)
        row["id"] = f"brand:{slug}"
        row["data"].update(
            name=slug,
            aliases=[],
            country=None,
            tier=tier,
            style_vec=vector,
            categories=[category],
            evidence=[
                {"path": path, "source_id": row["source_id"], "grade": "reported"}
                for path in ("/identity", f"/categories/{category}")
            ],
        )
        return row

    approve_rows(
        seeded,
        tmp_path / "brands.jsonl",
        target,
        candidate("matching-same-tier", 3, {"stage_party": 1, "sweet_cool": 1}),
        candidate("matching-lower-tier", 2, {"sweet_cool": 1}),
        candidate("a-low-no-style", 1, {}),
        candidate("wrong-category", 2, {"stage_party": 1}, "outer"),
        candidate("higher-tier", 4, {"stage_party": 1}),
    )
    blocks = ask_blocks(seeded, "Norima 的穿搭")
    options = next(row for row in blocks if row["type"] == "dupes")["alternatives"]
    detail = seeded.get(f"/api/kb/looks/{LOOK}").json()
    assert detail["dupes"][0]["alternatives"] == options
    similar = [
        row
        for row in options
        if row["kind"] == "brand_hint" and row["level"] == "similar"
    ]
    budget = [
        row
        for row in options
        if row["kind"] == "brand_hint" and row["level"] == "budget"
    ]
    assert [row["brand"]["label"] for row in similar] == (
        ["matching-same-tier", "matching-lower-tier"] if target_tier else []
    )
    assert [row["brand"]["label"] for row in budget] == ["matching-lower-tier"]
    assert budget[0]["reason"] == "T2 价位，挑贴身丝绒短连衣裙，更接近原造型。"
    constrained = ask_blocks(seeded, "Norima 的穿搭", profile={"budget_cny": 399})
    affordable = next(row for row in constrained if row["type"] == "dupes")[
        "alternatives"
    ]
    hints = [row for row in affordable if row["kind"] == "brand_hint"]
    assert [row["brand"]["label"] for row in hints] == ["matching-lower-tier"]
    assert all(row["level"] == "budget" for row in hints)
    assert hints[0]["estimated_price_cny"]["max_minor"] > 39900
    assert "筛选 399 元以内" in hints[0]["reason"]


@pytest.fixture
def mock_kb_model(monkeypatch):
    import httpx

    from app.engine import llm

    original = httpx.AsyncClient

    def configure(handler):
        monkeypatch.setattr(
            llm.httpx,
            "AsyncClient",
            lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs),
        )

    return configure


@pytest.mark.parametrize(
    "case",
    [
        "success", "timeout", "bad_json", "unknown_brand", "cross_look", "known_brand",
        "repeat_status", "repeat_status_extended", "repeat_status_excerpt",
    ],
)
def test_ask_assistance_per_block(seeded, mock_kb_model, monkeypatch, case):
    import asyncio
    import json
    from uuid import uuid4

    import httpx

    monkeypatch.setenv("WEMUSE_LLM", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "fixture-token")
    monkeypatch.setattr(
        "app.kb.assistance.ASK_TIMEOUT", 0.025 if case == "timeout" else 1.5
    )

    async def handler(request):
        payload = json.loads(request.content)
        prompt = payload["messages"][0]["content"]
        assert "{c:键}" in prompt
        assert "FABLE" not in prompt and "fable-atelier" not in prompt
        if case.startswith("repeat_status"):
            assert "requested_event" in prompt
        if case == "timeout":
            await asyncio.sleep(0.2)
        summary = {
            "unknown_brand": "搭配 ACME Couture 的短裙。",
            "cross_look": "这场可以对照 {c:brand_1} 的短裙。",
            "known_brand": "这场的短裙来自 FABLE Atelier。",
            "repeat_status": (
                "{c:rule_fact_1}。当前库内暂无{c:requested_event}可核实的服装品牌来源。"
            ),
            "repeat_status_extended": (
                "{c:rule_fact_1}。当前库内暂无（{c:requested_event}）可核实的服装品牌来源, "
                "可以先按裙摆找近似版型。"
            ),
            "repeat_status_excerpt": (
                "{c:rule_fact_1}。暂无{c:requested_event}可核实的服装品牌来源。"
            ),
        }.get(case, "{c:rule_fact_1}。短连衣裙可以配低光泽外层，压住裙身的反光。")
        content = (
            "{"
            if case == "bad_json"
            else json.dumps(
                {
                    "summary": summary,
                    "follow_ups": [{"index": 0, "label": "按预算搜近色款"}],
                }
            )
        )
        return httpx.Response(
            200, json={"choices": [{"message": {"content": content}}]}
        )

    mock_kb_model(handler)
    question = {
        "query": "aerlo 第四次世界巡演首尔场安知白的穿搭",
        "client_turn_id": str(uuid4()),
    }
    response = seeded.post("/api/ask", json=question)
    assert response.status_code == 200, response.text
    body = response.json()
    blocks = body["blocks"]
    summary = next(row for row in blocks if row["type"] == "summary")
    related = next(row for row in blocks if row["type"] == "look_breakdown")
    followups = next(row for row in blocks if row["type"] == "follow_ups")
    recommendation = next(row for row in blocks if row["type"] == "recommendation")
    assert recommendation["generated_by"] == "rules"
    assert related["match"] == "related" and related["items"][0]["brand"]["id"] == BRAND
    if case == "success":
        assert summary["generated_by"] == "llm" and "FABLE Atelier" in summary["text"]
        assert summary["citation_ids"]
    else:
        assert summary["generated_by"] == "rules"
        example = summary["text"]
        assert "首尔场" not in example and "见面会" in example and "FABLE" in example
    if case not in {"timeout", "bad_json"}:
        assert (
            body["mode"] == "llm_assisted"
            and followups["suggestions"][0]["label"] == "按预算搜近色款"
        )
    else:
        assert body["mode"] == "rules"
    assert seeded.post("/api/ask", json=question).json() == body


def test_model_rewrite_and_text_validation(seeded, mock_kb_model, monkeypatch):
    import json

    import httpx

    from app.kb.assistance import validate_free_text

    assert validate_free_text("腰线和裙摆各留一点余量。", set())
    assert validate_free_text("先筛选 300 元以内。", set(), allowed_numbers={"300 元"})
    assert not validate_free_text("现价二百元。", set())
    assert not validate_free_text("现价 ３００ 元。", set())
    assert not validate_free_text(
        "来自另一位演员韩某。", set(), dictionary={"韩某": {"person:test"}}
    )
    assert not validate_free_text("外套来自 Zørra。", set())
    monkeypatch.setenv("WEMUSE_LLM", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "fixture-token")

    def handler(request):
        data = json.loads(request.content)["contents"][0]["parts"][0]["text"]
        assert "person:norima" in data
        answer = json.dumps({"rewrite_ids": ["person:norima"]})
        return httpx.Response(
            200, json={"candidates": [{"content": {"parts": [{"text": answer}]}}]}
        )

    mock_kb_model(handler)
    response = seeded.post("/api/ask", json={"query": "安知柏的穿搭"})
    assert response.status_code == 200, response.text
    assert response.json()["mode"] == "llm_assisted"
    assert (
        response.json()["blocks"][0]["entities"][0]["entity"]["id"] == "person:norima"
    )


def sample_image(size=(50, 80), lower=(33, 33, 33)):
    from io import BytesIO

    from PIL import Image

    rgb = Image.new("RGB", size, (171, 39, 46))
    if lower:
        rgb.paste(lower, (0, size[1] * 9 // 16, *size))
    stream = BytesIO()
    rgb.save(stream, "PNG")
    return stream.getvalue()


@pytest.mark.parametrize(
    "size, lower, separated",
    [
        ((50, 80), (33, 33, 33), True),
        ((80, 50), (33, 33, 33), True),
        ((50, 80), (177, 43, 50), False),
        ((50, 80), None, False),
    ],
)
def test_palette_boxes_only_for_separable_bands(client, size, lower, separated):
    response = client.post(
        "/api/kb/images/parse",
        files={"file": ("palette.png", sample_image(size, lower), "image/png")},
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["mode"] == "palette"
    items = result["items"]
    assert all(
        item["needs_confirmation"] and item["category"] is None for item in items
    )
    if separated:
        assert len(items) == 2
        assert [item["colors"][0]["hex"] for item in items] == ["#AB272E", "#212121"]
        upper_box, lower_box = (item["bbox"] for item in items)
        assert upper_box[1] + upper_box[3] <= lower_box[1] + 1e-9
        assert upper_box[0] == lower_box[0] and upper_box[2] == lower_box[2]
        for x, y, w, h in (upper_box, lower_box):
            assert 0 <= x < x + w <= 1 and 0 <= y < y + h <= 1
    else:
        assert len(items) == 1 and items[0]["bbox"] is None


def test_image_palette_patch_ownership_and_ask(seeded, tmp_path):
    from uuid import uuid4

    response = seeded.post(
        "/api/kb/images/parse",
        files={"file": ("look.png", sample_image(), "image/png")},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["mode"] == "palette" and body["palette"]
    assert (
        body["items"][0]["needs_confirmation"]
        and body["items"][0]["brand_candidates"] == []
    )
    image = f"/api/kb/images/{body['image_id']}"
    ask_image = {"query": "找平替", "image_id": body["image_id"]}
    blocks = seeded.post("/api/ask", json=ask_image).json()["blocks"]
    assert (
        next(row for row in blocks if row["type"] == "status_note")["code"]
        == "image_confirmation"
    )
    foreign = {"X-WeMuse-Session": str(uuid4())}
    assert seeded.post("/api/ask", json=ask_image, headers=foreign).status_code == 404
    patch = {
        "version": 1,
        "items": [
            {
                "observation_id": body["items"][0]["observation_id"],
                "category": "onepiece",
                "subcategory": "mini_dress",
                "color_name": "红色",
                "material": "丝绒",
            }
        ],
    }
    assert seeded.patch(image, json=patch, headers=foreign).status_code == 404
    confirm = seeded.patch(image, json=patch)
    assert confirm.status_code == 200, confirm.text
    assert confirm.json()["items"][0]["evidence"] == "user_described"
    assert confirm.json()["items"][0]["bbox"] == body["items"][0]["bbox"]
    assert confirm.json()["items"][0]["brand_candidates"][0]["brand"]["id"] == BRAND
    assert seeded.patch(image, json=patch).status_code == 409
    blocks = seeded.post("/api/ask", json=ask_image).json()["blocks"]
    dupe = next(row for row in blocks if row["type"] == "dupes")
    assert dupe["target"]["subcategory"] == "mini_dress"
    assert seeded.delete(image).status_code == 204
    assert seeded.post("/api/ask", json=ask_image).status_code == 404
    assert list((tmp_path / "uploads").iterdir()) == []


def test_image_vlm_consent_and_risky_output(seeded, mock_kb_model, monkeypatch):
    import json

    import httpx

    monkeypatch.setenv("WEMUSE_VLM_PROVIDER", "openai_compat")
    monkeypatch.setenv("WEMUSE_VLM_MODEL", "fixture-vision")
    monkeypatch.setenv("OPENAI_API_KEY", "fixture-token")
    seen = []

    def handler(request):
        body = json.loads(request.content)
        assert body["model"] == "fixture-vision"
        assert (
            "data:image/jpeg;base64,"
            in body["messages"][0]["content"][1]["image_url"]["url"]
        )
        result = {
            "category": "onepiece",
            "subcategory": "mini_dress",
            "bbox": [0.1, 0.2, 0.5, 0.5],
        }
        if seen:
            result["brand"] = "Unaudited Clothing"
        seen.append(True)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps({"items": [result]}),
                        }
                    }
                ]
            },
        )

    mock_kb_model(handler)
    file = {"file": ("look.png", sample_image(), "image/png")}
    url = "/api/kb/images/parse"
    assert seeded.post(url, files=file).json()["mode"] == "palette"
    assert not seen
    body = seeded.post(url, files=file, data={"allow_external": "true"}).json()
    assert body["mode"] == "vlm" and body["items"][0]["brand_candidates"] == []
    assert (
        seeded.post(url, files=file, data={"allow_external": "true"}).json()["mode"]
        == "palette"
    )
    assert len(seen) == 2
    invalid = {"file": ("look.png", b"bad bytes", "image/png")}
    assert seeded.post(url, files=invalid).status_code == 415


def test_embedding_sync_excludes_private_sources(seeded, mock_kb_model, monkeypatch):
    import json

    import httpx
    from sqlalchemy import func

    from app.kb.embeddings import reindex_embeddings
    from app.kb.tables import EmbeddingRow

    with Session(seeded.app.state.engine) as db:
        serialize_write(db)
        assert not ingest(
            db, [FIXTURES / "editorial.jsonl"], kind="editorial", approve=True
        )["errors"]
        db.commit()
    monkeypatch.setenv("WEMUSE_EMBED_PROVIDER", "openai_compat")
    monkeypatch.setenv("WEMUSE_EMBED_MODEL", "fixture-embedding")
    monkeypatch.setenv("WEMUSE_EMBED_API_KEY", "fixture-token")

    def handler(request):
        payload = json.loads(request.content)
        assert str(request.url).endswith("/embeddings")
        assert "matin kim" not in str(payload) and "巴恩" not in str(payload)
        indexed = [
            {"index": i, "embedding": [3, 4]} for i in range(len(payload["input"]))
        ]
        return httpx.Response(200, json={"data": list(reversed(indexed))})

    mock_kb_model(handler)
    with Session(seeded.app.state.engine) as db:
        count = reindex_embeddings(db)
        assert count > 0
        assert db.scalar(select(func.count()).select_from(EmbeddingRow)) == count
        assert db.scalar(select(EmbeddingRow)).embedding == [0.6, 0.8]


def test_concurrent_client_turn_replays_once(seeded):
    from concurrent.futures import ThreadPoolExecutor
    from uuid import uuid4

    payload = {"query": "Norima", "client_turn_id": str(uuid4())}
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(
            pool.map(lambda _: seeded.post("/api/ask", json=payload), range(4))
        )
    assert all(response.status_code == 200 for response in responses)
    identifiers = {response.json()["turn_id"] for response in responses}
    assert len(identifiers) == 1
    thread_id = responses[0].json()["thread_id"]
    assert len(seeded.get(f"/api/ask/threads/{thread_id}").json()["turns"]) == 1
