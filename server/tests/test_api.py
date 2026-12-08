import json
from datetime import timedelta
from io import BytesIO
from itertools import pairwise
from uuid import uuid4

import pytest
from PIL import Image, ImageDraw
from sqlalchemy.orm import Session

from app.catalog import CHARTERS
from app.db import SessionRow, audit
from app.engine.memory import current_time


def test_catalog_reference_and_discovery_routes(client):
    assert client.get("/api/health").json() == {
        "ok": True,
        "engine": "rules",
        "version": "0.1.0",
    }
    meta = client.get("/api/meta").json()
    assert {key: len(meta[key]) for key in ("styles", "scenes", "evidence", "tiers")} == {
        "styles": 8,
        "scenes": 8,
        "evidence": 4,
        "tiers": 3,
    }
    assert len(client.get("/api/items").json()) == 114
    shoes = client.get("/api/items", params={"category": "shoes", "style": "retro"}).json()
    assert shoes and all(
        item["category"] == "shoes" and "retro" in item["styles"] for item in shoes
    )
    assert [row["version"] for row in client.get("/api/charters").json()] == [
        "v0.3",
        "v0.3",
    ]
    references = client.get("/api/references").json()
    assert [row["image_url"] for row in references] == [
        f"/refs/ref_{i:02}.jpg" for i in range(1, 9)
    ]
    parsed = client.post("/api/references/parse", json={"reference_id": "ref_01"}).json()
    assert parsed["palette"] == references[0]["palette"]
    assert parsed["source"] == {"type": "preset", "reference_id": "ref_01"}
    explore = client.get("/api/explore").json()
    assert [len(series["looks"]) for series in explore["series"]] == [4, 4]
    assert all(
        look["charter"]["series"] == series["key"]
        for series in explore["series"]
        for look in series["looks"]
    )
    assert len(explore["breakdowns"]) >= 4
    assert all(
        len(detail["indicators"]) == 5 and 3 <= len(detail["lessons"]) <= 4
        for detail in explore["breakdowns"]
    )
    detail = client.get(f"/api/explore/breakdowns/{explore['breakdowns'][0]['id']}").json()
    assert detail == explore["breakdowns"][0]
    hot = explore["hot_72h"]
    assert [row["rank"] for row in hot] == list(range(1, 9))
    for metric in ("saves", "remixes", "grounded_critiques"):
        counts = [row[metric] for row in hot]
        assert all(a > b > 0 for a, b in pairwise(counts))
    hot_look = hot[0]["look"]
    assert client.post(
        "/api/interactions", json={"look_id": hot_look["id"], "type": "favorite"}
    ).is_success
    assert client.post(
        "/api/interactions",
        json={"look_id": hot_look["id"], "type": "reject", "note": "场景：适合日常短会"},
    ).is_success
    assert client.post(
        f"/api/looks/{hot_look['id']}/swap", json={"slot": "shoes", "item_id": "shoes_22"}
    ).is_success
    updated = client.get("/api/explore").json()["hot_72h"][0]
    assert updated["look"]["id"] == hot_look["id"]
    for metric in ("saves", "remixes", "grounded_critiques"):
        assert updated[metric] == hot[0][metric] + 1
    assert client.get(f"/api/looks/{hot_look['id']}").is_success


@pytest.mark.parametrize(
    ("format_", "mime"),
    [
        ("PNG", "image/png"),
        ("JPEG", "image/jpeg"),
        ("WEBP", "image/webp"),
    ],
)
def test_reference_upload_quantizes_actual_pixels(client, tmp_path, format_, mime):
    image = Image.new("RGB", (50, 100))
    paint = ImageDraw.Draw(image)
    colors = ["#232426", "#70343D", "#E8DFCB", "#344F95", "#697459"]
    for index, color in enumerate(colors):
        paint.rectangle((index * 10, 0, index * 10 + 9, 99), fill=color)
    data = BytesIO()
    image.save(data, format=format_, quality=100, lossless=True)
    response = client.post(
        "/api/references/parse", files={"file": ("strip", data.getvalue(), mime)}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["source"] == {"type": "upload", "reference_id": None}
    assert len(body["palette"]) == 5
    if format_ != "JPEG":
        assert set(body["palette"]) == set(colors)
    assert 2 <= len(body["detected_items"]) <= 4 and len(body["questions"]) <= 2
    assert all(
        attr["evidence"] == "image_inferred"
        for item in body["detected_items"]
        for attr in item["attributes"]
    )
    assert next((tmp_path / "uploads").iterdir()).read_bytes() == data.getvalue()


def test_generate_from_upload_reuses_detected_shapes_and_colors(client):
    image = Image.new("RGB", (80, 160), "#ECE5D6")
    paint = ImageDraw.Draw(image)
    paint.rectangle((0, 76, 79, 126), fill="#66674D")
    paint.rectangle((0, 128, 79, 159), fill="#344F95")
    data = BytesIO()
    image.save(data, format="PNG")
    parsed = client.post(
        "/api/references/parse",
        files={"file": ("reference.png", data.getvalue(), "image/png")},
    ).json()
    response = client.post(
        "/api/looks/generate",
        json={
            "source": {"type": "reference", "parsed": parsed},
            "style_mix": {"street": 0.9, "preppy": 0.1},
        },
    )
    assert response.is_success, response.text
    safe, personal, breakthrough = response.json()["looks"]
    assert {entry["slot"]: entry["item"]["render"]["shape"] for entry in safe["items"]} == {
        item["category"]: item["shape"] for item in parsed["detected_items"]
    }
    assert safe["items"][-1]["item"]["color"]["hex"] == "#30394C"
    assert personal["target_style"]["key"] == "preppy"
    assert breakthrough["target_style"]["key"] not in {"preppy", "street"}
    assert "承接街头" in breakthrough["details"]["layering"]


def test_preset_dress_stays_core_when_cold_and_is_rechecked_on_edit(client):
    source = {"type": "reference", "reference_id": "ref_02"}
    preference = {"urban_minimal": 0.85, "preppy": 0.15}
    mild = client.post("/api/looks/generate", json={"source": source, "style_mix": preference})
    assert mild.is_success, mild.text
    safe = mild.json()["looks"][0]
    assert safe["core_item_id"] == "onepiece_11"
    assert [entry["item"]["id"] for entry in safe["items"]] == [
        "outer_24",
        "onepiece_11",
        "shoes_11",
    ]

    cold = client.post(
        "/api/looks/generate",
        json={
            "source": source,
            "style_mix": preference,
            "weather": {
                "city": "Beijing",
                "temp_c": 2,
                "condition": "sunny",
                "label": "晴 2°C",
            },
        },
    )
    assert cold.is_success, cold.text
    safe = cold.json()["looks"][0]
    outer, dress, boots = (entry["item"] for entry in safe["items"])
    assert dress["id"] == safe["core_item_id"] == "onepiece_11"
    assert outer["render"]["shape"] == "coat_long" and outer["warmth"] == 5
    assert outer["color"]["name"] == "炭灰" and boots["render"]["shape"] == "tall_boots"
    assert safe["check"]["status"] == "conditional_tension"
    note = next(note for note in safe["check"]["notes"] if "高领羊毛针织" in note["text"])
    assert note["status"] == "conditional_tension"
    assert set(note["item_ids"]) == {outer["id"], dress["id"], boots["id"]}

    look_id = safe["id"]
    edit = client.post(f"/api/looks/{look_id}/modify", json={"instruction": "保留连衣裙"})
    assert edit.is_success, edit.text
    assert edit.json()["look"]["core_item_id"] == dress["id"]
    assert edit.json()["look"]["check"]["status"] == "conditional_tension"
    swap = client.post(f"/api/looks/{look_id}/swap", json={"slot": "shoes", "item_id": "shoes_11"})
    assert swap.status_code == 409 and swap.json()["error"]["code"] == "hard_conflict"


def test_bad_uploads_and_api_errors(client):
    cases = [
        (
            client.post(
                "/api/references/parse",
                files={"file": ("bad.png", b"fake", "image/png")},
            ),
            415,
        ),
        (
            client.post(
                "/api/references/parse",
                files={"file": ("bad", b"x" * (8 * 1024 * 1024 + 1), "image/png")},
            ),
            413,
        ),
        (client.post("/api/references/parse", json={"reference_id": "no-ref"}), 404),
        (client.get("/api/items?style=bad"), 422),
        (client.get("/api/unknown"), 404),
    ]
    for response, status in cases:
        assert response.status_code == status, response.text
        assert set(response.json()["error"]) == {"code", "message"}


def test_generate_persist_and_stream(client, generation):
    result = client.post("/api/looks/generate", json=generation)
    assert result.status_code == 200, result.text
    body = result.json()
    assert len(body["looks"]) == 3
    assert body["formulas"] == [look["formula"] for look in body["looks"]]
    assert client.get(f"/api/looks/{body['looks'][0]['id']}").json() == body["looks"][0]
    with client.stream("POST", "/api/looks/generate/stream", json=generation) as response:
        assert response.headers["content-type"].startswith("text/event-stream")
        frames = response.read().decode().strip().split("\n\n")
    events = []
    for frame in frames:
        name, data = frame.split("\n")
        events.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    assert [name for name, _ in events] == [
        "parsed",
        *["formula"] * 3,
        *["look"] * 3,
        "done",
    ]
    assert [data["formula"] for _, data in events[1:4]] == body["formulas"]
    assert [data["tier"] for _, data in events[1:4]] == [
        "safe",
        "personal",
        "breakthrough",
    ]
    assert set(events[-1][1]) == {"task_id", "elapsed_ms"}
    for _, look in events[4:7]:
        assert client.get(f"/api/looks/{look['id']}").json() == look


def test_lock_swap_modify_save_and_session_isolation(client):
    look = client.get("/api/muse/deck").json()[0]["look"]
    look_id = look["id"]
    shoes = look["items"][-1]["item"]["id"]
    outer = look["items"][0]["item"]["id"]
    locked = client.post(f"/api/looks/{look_id}/lock", json={"item_id": outer, "locked": True})
    assert locked.json()["items"][0]["locked"]
    other = {"X-WeMuse-Session": str(uuid4())}
    assert not client.get(f"/api/looks/{look_id}", headers=other).json()["items"][0]["locked"]
    assert (
        client.post(
            f"/api/looks/{look_id}/swap", json={"slot": "outer", "item_id": "outer_02"}
        ).status_code
        == 409
    )
    alts = client.get(f"/api/looks/{look_id}/alternatives", params={"slot": "shoes"}).json()
    assert 6 <= len(alts) <= 8
    alt = next(choice for choice in alts if choice["predicted"] == "compatible")
    swapped = client.post(
        f"/api/looks/{look_id}/swap",
        json={"slot": "shoes", "item_id": alt["item"]["id"]},
    )
    assert swapped.status_code == 200, swapped.text
    assert swapped.json()["parent_id"] == look_id and swapped.json()["version"] == 2
    assert swapped.json()["items"][-1]["item"]["id"] != shoes
    modified = client.post(
        f"/api/looks/{look_id}/modify",
        json={"instruction": "保留外套，换成适合通勤的鞋"},
    )
    assert modified.status_code == 200, modified.text
    assert modified.json()["diff"][0]["slot"] == "shoes"
    assert modified.json()["interpretation"]["keep"] == ["outer"]
    failed = client.post(f"/api/looks/{look_id}/modify", json={"instruction": "随缘吧"})
    assert failed.status_code == 400 and failed.json()["error"]["code"] == "unparsed"
    private_id = modified.json()["look"]["id"]
    assert client.get(f"/api/looks/{private_id}", headers=other).status_code == 404
    for state in ("favorite", "plan", "worn"):
        saved = client.post("/api/interactions", json={"look_id": private_id, "type": state})
        assert state in saved.json()["saved_state"]
        assert client.get(f"/api/me/looks?state={state}").json()[0]["id"] == private_id
    assert client.post(
        "/api/interactions", json={"look_id": private_id, "type": "unfavorite"}
    ).is_success
    assert client.get("/api/me/looks?state=favorite").json() == []


def test_commute_shoe_edit_respects_formality_and_heel(client):
    look = client.get("/api/looks/look_deck_01").json()
    response = client.post(
        f"/api/looks/{look['id']}/modify",
        json={"instruction": "保留外套，换成适合通勤的鞋"},
    )
    assert response.is_success, response.text
    edited = response.json()["look"]
    assert edited["items"][0] == look["items"][0]
    shoes = edited["items"][-1]["item"]
    assert shoes["id"] != look["items"][-1]["item"]["id"]
    assert "commute" in shoes["occasions"] and shoes["formality"] >= 3
    assert shoes["render"]["shape"] in {"loafers", "derby", "ankle_boots", "sneakers"}
    assert "细跟" not in shoes["name"] and "高跟" not in shoes["name"]
    if shoes["render"]["shape"] == "sneakers":
        assert shoes["render"]["texture"] == "leather"


def test_shoe_alternative_reasons_compare_the_actual_current_pair(client):
    response = client.post(
        "/api/looks/look_deck_01/swap", json={"slot": "shoes", "item_id": "shoes_17"}
    )
    assert response.is_success, response.text
    look_id = response.json()["id"]
    options = client.get(f"/api/looks/{look_id}/alternatives", params={"slot": "shoes"}).json()
    assert len(options) == 8
    reasons = {row["item"]["id"]: row["reason"] for row in options}
    loafer = reasons["shoes_01"]
    assert "微光换成哑光" in loafer
    assert "牛血红换成墨黑，压低脚下的明度" in loafer
    assert "细跟换成低跟" in loafer
    assert "正式度从 4 到 5 级" in loafer and "保暖从 5 到 3 级" in loafer
    assert "步行较多时" in loafer
    derby = reasons["shoes_22"]
    assert "相近明度" in derby and "保暖从 5 到 4 级" in derby
    assert all("牛血红" in reason or "细跟" in reason for reason in reasons.values())


def test_generated_copy_cites_charter_once_and_names_visible_color(client, generation):
    generation["locked_item_ids"] = ["outer_04"]
    response = client.post("/api/looks/generate", json=generation)
    assert response.is_success, response.text
    for look in response.json()["looks"]:
        core = next(entry["item"] for entry in look["items"] if entry["role"] == "core")
        assert look["title"].startswith(core["color"]["name"])
        charter = CHARTERS[look["target_style"]["key"]]
        citation = f"（{charter.label} {charter.version}）"
        copy = [
            *(relation["text"] for relation in look["material_relations"]),
            *(note["text"] for note in look["check"]["notes"]),
            look["swap_suggestion"]["reason"],
            look["details"]["silhouette"],
            look["details"]["layering"],
        ]
        assert sum(sentence.count(citation) for sentence in copy) == 1


def test_muse_today_memory_and_progress(client, generation):
    assert client.get("/api/me/style-card").json() is None
    deck = client.get("/api/muse/deck").json()
    assert len(deck) == 10
    assert len({max(entry["style_mix"], key=entry["style_mix"].get) for entry in deck}) == 8
    mix = client.post(
        "/api/muse/card",
        json={
            "votes": [
                {"card_id": "deck_01", "vote": "like"},
                {"card_id": "deck_02", "vote": "dislike"},
                {"card_id": "deck_03", "vote": "try"},
            ],
            "slider_mix": {"urban_minimal": 0.7, "quiet_luxury": 0.3},
        },
    ).json()
    assert abs(sum(mix["mix"].values()) - 1) < 1e-9
    assert mix["mix"]["urban_minimal"] > mix["mix"]["quiet_luxury"] > mix["mix"]["avant_romantic"]
    assert mix["summary"].count("。") == 2
    assert (
        client.put("/api/me/style-card", json={**mix, "name": "灰调衣架"}).json()["name"]
        == "灰调衣架"
    )
    assert client.get("/api/me/style-card").json()["name"] == "灰调衣架"
    progress = client.get("/api/me/progress").json()
    assert progress["account_age_days"] == 5 and progress["active_days_28"] == 3
    assert progress["thresholds"] == {
        "account_age_days": 14,
        "active_days_28": 8,
        "weeks_spanned": 2,
        "private_tasks": 3,
        "structured_critiques": 1,
    }
    assert not progress["unlocked"]
    black = client.post("/api/me/memories", json={"text": "今天不想穿黑色"}).json()
    slim = client.post("/api/me/memories", json={"text": "一直不穿紧身裤"}).json()
    explore = client.post("/api/me/memories", json={"text": "想试试工装风"}).json()
    assert black["scope"] == "today" and slim["scope"] == "long_term"
    today = client.get("/api/today?city=Beijing&seed=2").json()
    assert today["weather"] == {
        "city": "Beijing",
        "temp_c": 2,
        "condition": "sunny",
        "label": "晴 2°C",
    }
    assert 2 <= len(today["reasons"]) <= 5
    assert {memory["id"] for memory in today["memories_applied"]} == {
        black["id"],
        slim["id"],
        explore["id"],
    }
    result = client.post("/api/looks/generate", json=generation).json()
    for look in [today["look"], *result["looks"]]:
        assert all(
            "黑" not in entry["item"]["color"]["name"]
            and entry["item"]["render"]["shape"] != "slim_trousers"
            for entry in look["items"]
        )
    assert (
        client.patch(f"/api/me/memories/{black['id']}", json={"scope": "long_term"}).json()[
            "expires_at"
        ]
        is None
    )
    assert not client.patch(f"/api/me/memories/{slim['id']}", json={"active": False}).json()[
        "active"
    ]
    assert client.delete(f"/api/me/memories/{explore['id']}").status_code == 204
    assert len(client.get("/api/me/memories").json()) == 2


def test_today_shortcuts_apply_to_today_and_generation(client, generation):
    baseline_mix = client.get("/api/today").json()["look"]["target_style"]["mix"]
    shortcuts = [
        ("今天不想穿黑色", "today", "avoid_color", "黑"),
        ("今天要见客户", "today", "other", "formality:+1"),
        ("想暖和一点", "today", "other", "warmth:+1"),
        ("想试试复古", "explore", "prefer_style", "retro"),
    ]
    ids = set()
    for text, scope, kind, value in shortcuts:
        memory = client.post("/api/me/memories", json={"text": text}).json()
        assert memory["scope"] == scope
        assert memory["constraint"] == {"kind": kind, "value": value}
        assert bool(memory["expires_at"]) == (scope == "today")
        ids.add(memory["id"])

    assert client.post("/api/me/memories", json={"text": "想换个感觉"}).is_success
    today = client.get("/api/today").json()
    assert {memory["id"] for memory in today["memories_applied"]} == ids
    assert today["look"]["target_style"]["key"] == "retro"
    assert today["look"]["target_style"]["mix"]["retro"] > baseline_mix["retro"]
    response = client.post("/api/looks/generate", json={**generation, "weather": today["weather"]})
    assert response.is_success, response.text
    looks = response.json()["looks"]
    assert looks[0]["target_style"]["key"] == "urban_minimal"
    assert looks[-1]["target_style"]["key"] == "retro"
    assert all(look["target_style"]["mix"]["retro"] > 0 for look in looks)
    for look in [today["look"], *looks]:
        assert look["check"]["status"] != "hard_conflict"
        for entry in look["items"]:
            item = entry["item"]
            assert "黑" not in item["color"]["name"]
            assert item["warmth"] >= (5 if entry["slot"] == "outer" else 4)
            assert item["formality"] >= 3


def look_fit(look: dict) -> tuple[float, int]:
    items = [entry["item"] for entry in look["items"]]
    return sum(item["formality"] for item in items) / len(items), sum(
        item["warmth"] for item in items
    )


@pytest.mark.parametrize("seed", [0, 7])
def test_today_exploration_preserves_formality_and_warmth(client, seed):
    url = f"/api/today?seed={seed}"
    meeting = client.post("/api/me/memories", json={"text": "今天要见客户"}).json()
    meeting_only = client.get(url).json()["look"]
    meeting_path = f"/api/me/memories/{meeting['id']}"
    assert client.patch(meeting_path, json={"active": False}).is_success
    warm = client.post("/api/me/memories", json={"text": "想暖和一点"}).json()
    warm_only = client.get(url).json()["look"]
    assert client.patch(meeting_path, json={"active": True}).is_success
    retro = client.post("/api/me/memories", json={"text": "想试试复古"}).json()

    response = client.get(url)
    assert response.is_success, response.text
    today = response.json()
    formality, warmth = look_fit(today["look"])
    assert formality >= look_fit(meeting_only)[0] - 0.25
    assert warmth >= look_fit(warm_only)[1]
    assert {memory["id"] for memory in today["memories_applied"]} == {
        meeting["id"],
        warm["id"],
        retro["id"],
    }
    assert any(
        f"复古元素放在「{entry['item']['name']}」上。" in today["reasons"]
        for entry in today["look"]["items"]
        if entry["item"]["styles"].get("retro", 0) >= 0.5
    )


def test_today_explore_memory_alone_increases_retro_weight(client):
    original = client.get("/api/today").json()["look"]
    assert client.post("/api/me/memories", json={"text": "想试试复古"}).is_success
    explored = client.get("/api/today").json()["look"]
    assert explored["target_style"]["mix"]["retro"] > original["target_style"]["mix"]["retro"]
    assert (
        explored["score"]["breakdown"]["preference"] > original["score"]["breakdown"]["preference"]
    )


def test_today_explains_when_an_explore_style_has_no_place(client):
    for text in ("今天要见客户", "想暖和一点", "想试试运动休闲"):
        assert client.post("/api/me/memories", json={"text": text}).is_success

    today = client.get("/api/today").json()
    assert today["look"]["target_style"]["key"] != "athleisure"
    assert "今天先满足见客户的穿着要求，运动休闲留到周末。" in today["reasons"]


def test_generation_preserves_today_floors_and_hard_constraints(client, generation):
    generation["weather"] = {"city": "Beijing", "temp_c": 2, "condition": "snow", "label": "雪 2°C"}
    for text in ("一直不穿紧身裤", "今天要见客户"):
        memory = client.post("/api/me/memories", json={"text": text}).json()
    meeting_path = f"/api/me/memories/{memory['id']}"

    def generate() -> list[dict]:
        response = client.post("/api/looks/generate", json=generation)
        assert response.is_success, response.text
        return response.json()["looks"]

    formalities = [look_fit(look)[0] for look in generate()]
    assert client.patch(meeting_path, json={"active": False}).is_success
    assert client.post("/api/me/memories", json={"text": "想暖和一点"}).is_success
    warmths = [look_fit(look)[1] for look in generate()]
    assert client.patch(meeting_path, json={"active": True}).is_success
    assert client.post("/api/me/memories", json={"text": "想试试复古"}).is_success

    looks = generate()
    assert [look["tier"] for look in looks] == ["safe", "personal", "breakthrough"]
    for look, formality, warmth in zip(looks, formalities, warmths):
        assert look["check"]["status"] != "hard_conflict"
        assert look_fit(look)[0] >= formality - 0.25
        assert look_fit(look)[1] >= warmth
        for entry in look["items"]:
            item = entry["item"]
            assert item["warmth"] >= (5 if entry["slot"] == "outer" else 4)
            assert item["render"]["texture"] != "suede"
            if entry["slot"] == "bottom":
                assert item["render"]["shape"] != "slim_trousers" and item["silhouette"] != "fitted"


def test_formality_memory_excludes_low_formality_items(client, generation):
    payload = {**generation, "locked_item_ids": ["outer_17"]}
    assert client.post("/api/looks/generate", json=payload).is_success
    memory = client.post("/api/me/memories", json={"text": "正式一点"}).json()
    assert memory["constraint"] == {"kind": "other", "value": "formality:+1"}
    response = client.post("/api/looks/generate", json=payload)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "locked_conflict"
    assert "正式度" in response.json()["error"]["message"]


def test_nl_memory_persistence_and_public_feedback(client):
    look_id = client.get("/api/muse/deck").json()[0]["look"]["id"]
    changed = client.post(f"/api/looks/{look_id}/modify", json={"instruction": "不要黑色"})
    assert changed.status_code == 200, changed.text
    assert changed.json()["interpretation"]["memory"]["scope"] == "today"
    assert changed.json()["diff"]
    assert client.get("/api/me/memories").json()[0]["text"] == "不要黑色"
    feedback = client.post(
        "/api/interactions",
        json={
            "look_id": look_id,
            "type": "reject",
            "note": "材质：高光在办公室显得集中",
        },
    )
    assert feedback.status_code == 200
    assert client.get("/api/me/progress").json()["structured_critiques"] == 1


def test_cors(client):
    for origin in ["http://localhost:3000", "http://127.0.0.1:3000"]:
        response = client.options(
            "/api/looks/generate",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,x-wemuse-session",
            },
        )
        assert response.headers["access-control-allow-origin"] == origin


def test_progress_unlocks_from_distinct_dates_and_tasks(client, generation):
    client.get("/api/me/progress")
    session_id = client.headers["X-WeMuse-Session"]
    now = current_time()
    with Session(client.app.state.engine) as db:
        db.get(SessionRow, session_id).created_at = (now - timedelta(days=14)).isoformat()
        for offset in (6, 8, 9, 12, 14):
            audit(
                db,
                session_id,
                "reviewed-look",
                "worn",
                now - timedelta(days=offset),
                structured=offset == 6,
            )
        db.commit()
    assert client.post("/api/looks/generate", json=generation).is_success
    assert client.get("/api/me/progress").json()["unlocked"]
