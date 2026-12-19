from io import BytesIO
from unittest.mock import AsyncMock, Mock

import pytest
from PIL import Image

from app.kb import images, local_vision
from app.kb.taxonomy import valid_shape


def parse(client, **fields):
    image = Image.new("RGB", (90, 90), "white")
    image.paste("#1456AB", (30, 30, 60, 60))
    buf = BytesIO()
    image.save(buf, "PNG")
    return client.post(
        "/api/kb/images/parse",
        data=fields,
        files={"file": ("crop.png", buf.getvalue(), "image/png")},
    )


@pytest.fixture
def external(monkeypatch):
    monkeypatch.setenv("WEMUSE_VLM_MODEL", "fixture")
    monkeypatch.setattr(images, "configured_provider", lambda *_: object())
    response = AsyncMock(return_value=None)
    monkeypatch.setattr(images, "json_response", response)
    return response


def test_single_is_opt_in_and_consent_is_independent(client, external, monkeypatch):
    classify = Mock(return_value=("bag", "other", ()))
    monkeypatch.setattr(local_vision, "classify", classify)
    assert parse(client, single_item="off").json()["palette"][0] == "#FFFFFF"
    classify.assert_not_called()
    body = parse(client, single_item="true").json()
    external.assert_not_awaited()
    assert body["mode"] == "local" and body["palette"] == ["#1456AB"]
    (item,) = body["items"]
    assert item["category"] == "bag" and item["subcategory"] == "other"
    assert item["needs_confirmation"] and item["evidence"] == "image_inferred"
    assert item["colors"][0]["hex"] == "#1456AB" and not item["brand_candidates"]


@pytest.mark.parametrize(
    "fields",
    [
        {"single_item": "bad"},
        {"allow_external": ["off", "on"]},
        {"single_item": ["true", "true"]},
        {"single_item": "1", "allow_external": "bad"},
    ],
)
def test_bad_flags(client, external, fields):
    assert parse(client, **fields).status_code == 422
    external.assert_not_awaited()


def test_single_external_uses_controlled_fields(client, external, monkeypatch):
    monkeypatch.setattr(local_vision, "classify", lambda _: pytest.fail("unexpected local call"))
    external.return_value = {
        "items": [
            {
                "category": "outer",
                "subcategory": "denim_jacket",
                "colors": None,
                "silhouette": "oversized",
                "material": "某品牌真皮",
                "bbox": [],
                "details": ["翻领", "某品牌", "翻领", "拉链", None, {}],
                "brand": "某品牌",
                "price": 300,
                "url": "https://example.org",
            }
        ]
    }
    body = parse(client, single_item="on", allow_external="true").json()
    assert body["mode"] == "vlm"
    (item,) = body["items"]
    assert item["colors"][0]["hex"] == "#1456AB" and item["material"] is None
    assert item["subcategory"] == "denim_jacket" and item["silhouette"] == "oversized"
    assert item["details"] == ["翻领", "拉链"] and not item["brand_candidates"]
    assert not {"brand", "price", "url"} & item.keys()
    prompt = external.await_args.args[1]
    for cat, keys in images.SINGLE_SHAPES.items():
        assert all(key in prompt and valid_shape(cat, key) for key in keys)


@pytest.mark.parametrize(
    "result",
    [
        None,
        {"items": []},
        {"items": [{"category": "invalid"}]},
        {"items": [{"category": "top"}, {"category": "bag"}]},
    ],
)
def test_external_failure_uses_local(client, external, monkeypatch, result):
    external.return_value = result
    monkeypatch.setattr(local_vision, "_load", lambda: lambda _: ("top", "tee", ()))
    body = parse(client, single_item="1", allow_external="1").json()
    external.assert_awaited_once()
    assert body["mode"] == "local" and body["items"][0]["subcategory"] == "tee"


def test_missing_corrupt_and_busy_fall_back(client, monkeypatch, tmp_path):
    monkeypatch.setattr(local_vision, "DIR", tmp_path)
    monkeypatch.setattr(local_vision, "_load", local_vision._load.__wrapped__)

    def palette():
        body = parse(client, single_item="true").json()
        (item,) = body["items"]
        assert body["mode"] == "palette" and item["category"] is None
        assert item["colors"][0]["hex"] == "#1456AB"

    palette()
    (tmp_path / "vision.onnx").write_bytes(b"corrupt")
    (tmp_path / "labels.json").write_bytes(b"corrupt")
    palette()
    monkeypatch.setattr(local_vision, "_load", lambda: lambda _: ("bottom", "shorts", ()))
    with local_vision._SLOT:
        palette()
    monkeypatch.setattr(local_vision, "_load", Mock(side_effect=RuntimeError))
    palette()
    assert images.center_palette(Image.new("RGB", (1, 1)))[0] == "#000000"


def test_optional_clip_pipeline(monkeypatch, tmp_path):
    import hashlib
    import json

    np = pytest.importorskip("numpy")
    ort = pytest.importorskip("onnxruntime")
    monkeypatch.setattr(local_vision, "DIR", tmp_path)
    monkeypatch.setattr(local_vision, "_load", local_vision._load.__wrapped__)
    monkeypatch.setattr(local_vision, "VISION", hashlib.sha256(b"fixture").hexdigest())
    (tmp_path / "vision.onnx").write_bytes(b"fixture")
    vectors = np.eye(2, 512, dtype=np.float32)
    data = json.dumps(
        {
            "labels": [["top", "tee"], ["onepiece", "mini_dress"]],
            "vectors": vectors.tolist(),
        }
    ).encode()
    (tmp_path / "labels.json").write_bytes(hashlib.sha256(data).hexdigest().encode() + b"\n" + data)
    session = Mock()
    session.run.return_value = [vectors[1:]]
    monkeypatch.setattr(ort, "InferenceSession", Mock(return_value=session))
    rgb = Image.new("RGB", (90, 60), "red")
    assert local_vision.classify(rgb) is None
    rgb.putpixel((0, 0), (0, 0, 0))
    assert local_vision.classify(rgb) == ("onepiece", "other", ())
    pixels = session.run.call_args.args[1]["pixel_values"]
    assert pixels.shape == (1, 3, 224, 224) and pixels.dtype == np.float32
    assert pixels[0, 0, 0, 0] > 0 > pixels[0, 1, 0, 0]
    session.run.return_value = [vectors[1:] * np.nan]
    assert local_vision.classify(rgb) is None


def test_open_coat_prefers_matching_panels_over_inner_layer():
    rgb = Image.new("RGB", (150, 150), "black")
    rgb.paste("white", (54, 0, 96, 150))
    colors = list(dict.fromkeys(images.center_palette(rgb)))
    assert colors[0] == "#FFFFFF"
    assert images.outer_palette(rgb, colors)[0] == "#000000"
    rgb.paste("red", (100, 0, 150, 150))
    assert images.outer_palette(rgb, colors) == colors


def test_sleeve_evidence_and_ambiguity():
    np = pytest.importorskip("numpy")
    assert local_vision.sleeve_hint(np.array([[0.3, 0.28, 0.27], [0.29, 0.27, 0.26]])) == ("短袖",)
    assert not local_vision.sleeve_hint(np.array([[0.3, 0.28, 0.27], [0.29, 0.31, 0.26]]))
    assert not local_vision.sleeve_hint(np.array([[0.3, 0.299, 0.27], [0.3, 0.299, 0.26]]))
    assert images.consistent_details(["无袖", "短袖", "扭结"]) == ["扭结"]


def test_attribute_consensus_rejects_weak_and_conflicting_crops():
    np = pytest.importorskip("numpy")
    scores = np.array([[0.27, 0.21, 0.24], [0.26, 0.23, 0.21], [0.29, 0.22, 0.26]])
    assert local_vision.attribute_hint(scores, ("翻领", "连帽", "")) == ("翻领",)
    assert local_vision.attribute_hint(scores, ("", "连帽", "翻领")) == ()
    assert local_vision.attribute_hint(scores / 10, ("翻领", "连帽", "")) == ()
    scores[0][1] = 0.31
    assert local_vision.attribute_hint(scores, ("翻领", "连帽", "")) == ()
