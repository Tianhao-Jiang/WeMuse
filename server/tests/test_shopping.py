from io import BytesIO
from uuid import uuid4

import pytest
from PIL import Image

from app.kb.images import SINGLE_SHAPES
from app.kb.shopping import SHAPE_OPTIONS, SearchRequest, search_terms

ROOT = "/api/kb/images"


@pytest.fixture
def scan(client):
    buf = BytesIO()
    Image.new("RGB", (80, 100), "black").save(buf, "JPEG")
    row = client.post(
        f"{ROOT}/parse",
        data={"single_item": "true"},
        files={"file": ("crop.jpg", buf.getvalue(), "image/jpeg")},
    ).json()
    return f"{ROOT}/{row['image_id']}", {
        "observation_id": row["items"][0]["observation_id"],
        "version": row["version"],
        "category": "outer",
        "subcategory": "denim_jacket",
        "color": "蓝色",
        "details": ["短款", "牛仔"],
        "budget_cny": None,
    }


def test_confirmation_and_budget(client, scan):
    path, body = scan
    url = f"{path}/search"
    data = client.post(url, json=body).json()
    assert [q["text"] for q in data["queries"]] == [
        "蓝色 短款 牛仔夹克",
        "蓝色 牛仔夹克",
    ]
    assert data["products"] == []
    empty = client.post(url, json={**body, "details": [], "budget_cny": 1}).json()
    assert empty["queries"] == [{"kind": "precise", "text": "蓝色 牛仔夹克"}]
    assert empty["products"] == []
    assert empty["styling"]["style"] == "复古工装"
    for change in (
        {"category": "bag"},
        {"details": ["某品牌"]},
        {"details": ["长袖"] * 2},
        {"budget_cny": 0},
        {"budget_cny": True},
        {"observation_id": "missing"},
        {"color": "https://example.com"},
        {"url": "https://example.com"},
    ):
        assert client.post(url, json={**body, **change}).status_code == 422


def test_search_is_session_scoped(client, scan):
    path, body = scan
    url = f"{path}/search"
    foreign = {"X-WeMuse-Session": str(uuid4())}
    assert client.post(url, json=body, headers=foreign).status_code == 404
    assert client.post(url, json={**body, "version": 2}).status_code == 409
    assert client.delete(path).status_code == 204
    assert client.post(url, json=body).status_code == 404


def test_options_cover_recognition(client):
    options = client.get(f"{ROOT}/options").json()
    assert len(options["shapes"]) == sum(map(len, SHAPE_OPTIONS.values()))
    for category, keys in SINGLE_SHAPES.items():
        assert set(keys) <= SHAPE_OPTIONS[category].keys()


def test_specific_color_and_broader_shape(client, scan):
    path, body = scan
    body.update(subcategory="coat_long", details=[], color="黑色", budget_cny=500)
    data = client.post(f"{path}/search", json=body).json()
    assert [q["text"] for q in data["queries"]] == ["黑色 长大衣", "黑色 大衣"]
    assert not data["products"]
    assert (
        search_terms(SearchRequest(**body, use_brand=True), "Brand")[0]["text"]
        == "Brand 黑色 长大衣"
    )
    assert "Brand" not in search_terms(SearchRequest(**body), "Brand")[0]["text"]


def test_taobao_opt_in_and_filtering(client, scan, monkeypatch):
    import hmac
    from urllib.parse import parse_qsl

    import httpx

    from app.kb import taobao

    path, body = scan
    body["kind"] = "precise"
    body["budget_cny"] = 500
    url = path + "/taobao"
    monkeypatch.delenv("WEMUSE_TBK_APP_KEY", raising=False)
    assert not client.get(ROOT + "/options").json()["taobao_enabled"]
    assert client.post(url, json=body).status_code == 503
    monkeypatch.setenv("WEMUSE_TBK_APP_KEY", "fixture")
    monkeypatch.setenv("WEMUSE_TBK_APP_SECRET", "test-secret")
    monkeypatch.setenv("WEMUSE_TBK_ADZONE_ID", "123")
    assert client.get(ROOT + "/options").json()["taobao_enabled"]
    row = {
        "item_id": "a",
        "item_basic_info": {
            "title": "短款牛仔夹克",
            "pict_url": "//img.alicdn.com/test.jpg",
        },
        "price_promotion_info": {"zk_final_price": "499.9"},
        "publish_info": {"click_url": "//item.taobao.com/item.htm?id=1"},
    }
    rows = [
        row,
        row,
        {},
        None,
        {**row, "item_id": "b", "price_promotion_info": {"zk_final_price": "500.01"}},
        {
            **row,
            "item_id": "c",
            "publish_info": {"click_url": "https://taobao.com.example.org/"},
        },
    ]
    seen = []

    def handler(request):
        assert str(request.url) == taobao.ENDPOINT
        params = dict(parse_qsl(request.content.decode()))
        sign = params.pop("sign")
        assert params["q"] == "蓝色 短款 牛仔夹克" and params["end_price"] == "500"
        assert set(params) == {
            "method",
            "app_key",
            "timestamp",
            "format",
            "v",
            "sign_method",
            "adzone_id",
            "q",
            "page_size",
            "end_price",
        }
        message = "".join(k + v for k, v in sorted(params.items()))
        assert sign == hmac.new(b"test-secret", message.encode(), "md5").hexdigest().upper()
        seen.append(1)
        if len(seen) > 1:
            raise httpx.ReadTimeout("upstream")
        return httpx.Response(
            200,
            json={"tbk_dg_material_optional_upgrade_response": {"result_list": {"map_data": rows}}},
        )

    original = httpx.Client
    monkeypatch.setattr(
        taobao.httpx,
        "Client",
        lambda **kw: original(transport=httpx.MockTransport(handler), **kw),
    )
    assert (
        client.post(url, json=body, headers={"X-WeMuse-Session": str(uuid4())}).status_code == 404
    )
    assert not seen
    response = client.post(url, json=body)
    assert response.json()["products"] == [
        {
            "price_cny": 499.9,
            "title": "短款牛仔夹克",
            "url": "https://item.taobao.com/item.htm?id=1",
            "image_url": "https://img.alicdn.com/test.jpg",
        }
    ]
    assert client.post(url, json=body).status_code == 502
    assert "test-secret" not in response.text


def test_web_search_and_privacy(client, scan, monkeypatch):
    from app.kb import web_lookup
    from app.kb.garment_text import match_name

    assert match_name(["EXAMPLEbrand", "newiwark"], ["Example Brand"]) == "Example Brand"
    assert match_name(["a brand", "b brand"], ["A Brand", "B Brand"]) is None
    assert match_name(["XX"], ["XX"]) is None
    path, body = scan
    url = path + "/web"
    monkeypatch.delenv("WEMUSE_WEB_SEARCH", raising=False)
    assert not client.get(ROOT + "/options").json()["web_enabled"]
    assert client.post(url, json=body).status_code == 503
    assert client.post(url, json={**body, "q": "text"}).status_code == 422
    calls = []
    monkeypatch.setattr(
        web_lookup,
        "lookup",
        lambda q, hint: calls.append((search_terms(q, hint)[0]["text"], hint)) or [],
    )
    foreign = {"X-WeMuse-Session": str(uuid4())}
    assert client.post(url, json=body, headers=foreign).status_code == 404
    assert client.post(url, json={**body, "version": 9}).status_code == 409
    assert not calls
    assert client.post(url, json={**body, "use_brand": True}).json() == {"results": []}
    assert calls == [("蓝色 短款 牛仔夹克", None)]

    row = {
        "type": "text_result",
        "domain": "shop.example",
        "title": "Example Brand coat",
        "url": "https://shop.example/item",
    }
    rows = [
        row,
        row,
        {**row, "url": "javascript:bad"},
        {**row, "url": "https://other.example/"},
        {**row, "url": "https://shop.example/other", "title": "Other brand"},
    ]

    from app.kb.web_candidates import rank

    request = SearchRequest(**{**body, "subcategory": "coat"})
    hits = rank(rows, request, "Example Brand")
    assert len(hits) == 1 and hits[0]["url"] == row["url"]
    assert len(rank(rows, request, None)) == 2


def test_color_sampling_avoids_center_occlusion():
    from app.kb.images import garment_palette

    rgb = Image.new("RGB", (100, 200), "#505050")
    rgb.paste("#E1A181", (30, 72, 70, 128))
    assert garment_palette(rgb)[0] == "#505050"


def test_product_ranking_and_locale_duplicates(scan):
    from app.kb.web_candidates import rank

    _, body = scan
    body.update(
        category="top",
        subcategory="tee",
        details=["水洗", "压字", "短袖"],
        color="灰色",
    )
    query = SearchRequest(**body)
    rows = [
        {"url": "https://store.example/" + path, "title": title}
        for path, title in [
            ("tees/1", "Brand Grey Tee"),
            ("en/tees/2", "Brand Acid Wash Embossed T-Shirt | Grey"),
            ("my/tees/2?ref=2", "Brand Grey Embossed T-shirt | Store MY"),
            ("tees/3", "Other Grey Tee"),
            ("tees/4", "Brand Grey Long Sleeve Tee"),
            ("tees/5", "Brand Red Tee"),
            ("collections/graphic", "Brand Grey T-shirts"),
            ("search?q=shirt", "Brand Grey T-shirt"),
            ("pants/1", "Brand Grey Jeans"),
            ("tees/6", "Brand Tee Dress"),
        ]
    ]
    rows[3]["snippet"] = "Brand"
    hits = rank(rows, query, "Brand")
    assert [h["url"].split("/")[-1] for h in hits] == ["2", "1"]
    assert hits[0]["matches"] == ["灰色", "水洗", "压字", "T恤"]
    assert all(h["thumbnail"] is None for h in hits)


def test_web_budget_and_conflicting_sleeves(client, scan, monkeypatch):
    from app.kb import web_lookup

    path, body = scan
    monkeypatch.setattr(web_lookup, "lookup", lambda *_: pytest.fail("unexpected provider call"))
    for changes in ({"budget_cny": 500}, {"details": ["短袖", "无袖"]}):
        assert client.post(path + "/web", json={**body, **changes}).status_code == 422


def test_image_provider_product_only_and_no_image_upload(client, scan, monkeypatch):
    import httpx

    path, body = scan
    monkeypatch.setenv("WEMUSE_WEB_SEARCH", "serpapi")
    monkeypatch.delenv("WEMUSE_SERPAPI_KEY", raising=False)
    assert not client.get(ROOT + "/options").json()["web_enabled"]
    monkeypatch.setenv("WEMUSE_SERPAPI_KEY", "fixture")
    assert client.get(ROOT + "/options").json()["web_enabled"]
    row = {
        "title": "蓝色短款牛仔夹克",
        "thumbnail": "https://serpapi.com/searches/ab12/images/cdef.jpeg",
        "is_product": True,
        "link": "https://store.example/p123",
    }
    payload = {
        "images_results": [
            None,
            row,
            {**row, "link": "https://store.example/p124", "is_product": False},
            {
                **row,
                "link": "https://other.example/jacket",
                "thumbnail": "https://example.org/foo",
            },
            {**row, "link": "javascript:bad"},
        ]
    }

    def get(url, *, params, timeout):
        assert url == "https://serpapi.com/search.json" and timeout <= 12
        assert params == {
            "engine": "google_images",
            "q": "蓝色 短款 牛仔夹克",
            "api_key": "fixture",
            "hl": "zh-cn",
            "safe": "active",
        }
        return httpx.Response(200, json=payload, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx, "get", get)
    result = client.post(path + "/web", json=body).json()["results"]
    assert [h["thumbnail"] for h in result] == [row["thumbnail"], None]
    payload.update(error="fixture")
    error = client.post(path + "/web", json=body)
    assert error.status_code == 502 and "fixture" not in error.text


def test_top_search_rejects_contradictions_and_merges_regional_titles(scan):
    from app.kb.web_candidates import rank

    _, body = scan
    body.update(category="top", subcategory="other", details=["无袖", "扭结"], color="黑色")
    title = "Black Sleeveless Twist Waist Top"
    rows = [
        {"url": "https://shop.test/top", "title": title + " | Shop"},
        {"url": "https://shop.co.uk/alt", "title": "Shop " + title + " on Shop"},
        {"url": "https://shop.test/1", "title": "Black Longsleeve Twist Top"},
        {"url": "https://shop.test/2", "title": "Sleeveless Twist Top in Stone"},
        {"url": "https://shop.test/3", "title": "Black Twist Top Dress"},
    ]
    (hit,) = rank(rows, SearchRequest(**body), None)
    assert hit["title"] == rows[0]["title"]
    assert hit["matches"] == ["黑色", "无袖", "扭结", "上装"]


def test_aggregator_reprints_prefer_named_store(scan):
    from app.kb.web_candidates import rank

    _, body = scan
    body.update(category="top", subcategory="other", details=["无袖", "扭结"], color="黑色")
    rows = [
        {
            "url": "https://compare.test/p1",
            "title": "Store Black Cowl Neck Sleeveless Top Twist Waist Detail",
        },
        {
            "url": "https://store.test/p1",
            "title": "Store Cowl Neck Sleeveless Top with Twist Waist Detail in Black | Store",
        },
        {"url": "https://store.test/p2", "title": "Store Sleeveless Twist Top"},
        {"url": "https://other.test/p3", "title": "Store Sleeveless Twist Top"},
    ]
    hits = rank(rows, SearchRequest(**body), None)
    assert hits[0]["url"] == "https://store.test/p1"
    assert len(hits) == 3  # Short generic titles alone cannot identify a cross-site duplicate.


def test_style_and_exercise_for_every_scan_shape():
    from app.kb.scan_styling import styling
    from app.kb.shopping import Features

    for category, options in SHAPE_OPTIONS.items():
        for shape in options:
            body = Features(category=category, subcategory=shape, color=None, details=[])
            guide = styling(body)
            assert guide["style"] and guide["cut"] and guide["focus"]
            first, second = guide["looks"]
            assert first["title"] != second["title"]
            assert first["pieces"] != second["pieces"]
            for look in guide["looks"]:
                assert look["swap"] not in look["pieces"]
                assert look["reason"] != look["compare"]
                assert all(p["hex"].startswith("#") for p in [*look["pieces"], look["swap"]])


def test_retune_styling_after_editing_terms(client, scan):
    path, body = scan
    body.update(category="top", subcategory="tee", color="灰色", details=["短袖", "水洗", "压字"])
    first = client.post(path + "/search", json=body).json()["styling"]
    assert first["style"] == "复古街头" and "压字" in first["cut"] and "水洗" in first["focus"]
    body.update(subcategory="other", color="黑色", details=["无袖", "扭结"])
    second = client.post(path + "/search", json=body).json()["styling"]
    assert "扭结" in second["cut"] and first["looks"] != second["looks"]
    body["details"] = ["无袖"]
    third = client.post(path + "/search", json=body).json()["styling"]
    assert "扭结" not in str(third) and "肩" in third["cut"]
    body["color"] = "白色"
    fourth = client.post(path + "/search", json=body).json()["styling"]
    assert fourth["focus"] != third["focus"]
    assert fourth["looks"][0]["pieces"] != third["looks"][0]["pieces"]
