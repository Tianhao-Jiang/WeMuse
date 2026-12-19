"""Offline CLIP inference. Only the manual setup script fetches model files."""

import hashlib
import json
import logging
from collections.abc import Callable
from functools import cache
from pathlib import Path
from threading import Lock
from typing import get_args

from PIL import Image, ImageOps

from app.kb.taxonomy import Category, valid_shape

DIR = Path(__file__).resolve().parents[2] / "var" / "clip"
VISION = "583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299"
_SLOT = Lock()
Prediction = tuple[Category, str, tuple[str, ...]]
logger = logging.getLogger(__name__)


@cache
def _load() -> Callable[[Image.Image], Prediction] | None:
    model = DIR / "vision.onnx"
    index = DIR / "labels.json"
    if not model.is_file() or not index.is_file():
        return None
    try:
        if index.stat().st_size > 2_000_000 or model.stat().st_size > 100_000_000:
            raise ValueError("Unexpected file size")
        digest, data = index.read_bytes().split(b"\n", 1)
        if hashlib.sha256(data).hexdigest().encode() != digest:
            raise ValueError("Invalid label index")
        raw = model.read_bytes()
        if hashlib.sha256(raw).hexdigest() != VISION:
            raise ValueError("Invalid CLIP model")

        import numpy as np
        import onnxruntime as ort

        ort.disable_telemetry_events()
        payload = json.loads(data)
        labels = [(cat, key) for cat, key in payload["labels"]]
        if not labels or any(
            cat not in get_args(Category) or not valid_shape(cat, key) for cat, key in labels
        ):
            raise ValueError("Invalid labels")
        vectors = np.asarray(payload["vectors"], dtype=np.float32)
        if vectors.shape != (len(labels), 512) or not np.allclose(
            np.linalg.norm(vectors, axis=1), 1, atol=1e-4
        ):
            raise ValueError("Invalid vectors")
        sleeves = None
        if "sleeves" in payload:
            sleeves = np.asarray(payload["sleeves"], dtype=np.float32)
            if sleeves.shape != (2, 3, 512) or not np.allclose(
                np.linalg.norm(sleeves, axis=2), 1, atol=1e-4
            ):
                raise ValueError("Invalid sleeve vectors")
        attrs = {}
        for key in ("pattern", "collar"):
            raw_vectors = payload.get("attributes", {}).get(key)
            if raw_vectors is None:
                continue
            matrix = np.asarray(raw_vectors, dtype=np.float32)
            if matrix.shape != (3, 5, 512) or not np.allclose(
                np.linalg.norm(matrix, axis=2), 1, atol=1e-4
            ):
                raise ValueError("Invalid attribute vectors")
            attrs[key] = matrix
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        session = ort.InferenceSession(raw, options, providers=["CPUExecutionProvider"])
    except Exception:
        logger.exception("Local vision unavailable. Check dependencies and rerun setup.")
        return None

    def encode(rgb: Image.Image):
        crop = ImageOps.fit(rgb, (224, 224), method=Image.Resampling.BICUBIC)
        pixels = np.asarray(crop, dtype=np.float32) / 255
        pixels -= (0.48145466, 0.4578275, 0.40821073)
        pixels /= (0.26862954, 0.26130258, 0.27577711)
        inputs = {"pixel_values": pixels.transpose(2, 0, 1)[None]}
        embedding = session.run(["image_embeds"], inputs)[0][0]
        norm = np.linalg.norm(embedding)
        if not np.isfinite(norm) or norm == 0:
            raise ValueError("Invalid embedding")
        return embedding / norm

    def predict(rgb: Image.Image) -> Prediction:
        center = encode(rgb)
        whole = center
        combined = center
        # Keep the shoulders and hem visible on tall phone selections.
        if rgb.height > 1.35 * rgb.width:
            whole = encode(rgb.resize((224, 224), Image.Resampling.BICUBIC))
            combined = (
                center + whole + encode(rgb.crop((0, 0, rgb.width, round(rgb.height * 0.50))))
            )
        scores = vectors @ combined
        if scores.max() == scores.min():
            raise ValueError("Invalid scores")
        category, shape = labels[int(scores.argmax())]
        details = ()
        if category in ("onepiece", "top") and sleeves is not None:
            details = sleeve_hint(sleeves @ whole)
        if category in ("outer", "top", "bottom", "onepiece") and "pattern" in attrs:
            details += attribute_hint(
                attrs["pattern"] @ whole, ("纯色", "条纹", "格纹", "印花", "碎花")
            )
        if category == "outer" and "collar" in attrs:
            # Round and V neck scores are easily dominated by exposed skin and inner layers.
            details += attribute_hint(attrs["collar"] @ whole, ("翻领", "连帽", "", "高领", ""))
        return category, "other" if category == "onepiece" else shape, details

    return predict


def attribute_hint(scores, labels: tuple[str, ...]) -> tuple[str, ...]:
    winners = scores.argmax(axis=1)
    if not (winners == winners[0]).all():
        return ()
    label = labels[int(winners[0])]
    scores_by_label = sorted(scores.mean(axis=0))
    if not label or scores_by_label[-1] - scores_by_label[-2] < 0.009:
        return ()
    return (label,)


def sleeve_hint(scores) -> tuple[str, ...]:
    # Require agreement across both text templates. The margin is not a probability.
    first, second = scores
    if first.argmax() != second.argmax():
        return ()
    best = int(first.argmax())
    ordered = sorted((first + second) / 2)
    if ordered[-1] - ordered[-2] < 0.006:
        return ()
    return (("短袖", "长袖", "无袖")[best],)


def classify(rgb: Image.Image) -> Prediction | None:
    # Never queue uploads behind CPU inference or a cold model load.
    if not _SLOT.acquire(blocking=False):
        return None
    try:
        # CLIP always ranks a label, even when the selection has no visual features.
        if all(lo == hi for lo, hi in rgb.getextrema()):
            return None
        predict = _load()
        return predict(rgb) if predict else None
    except Exception:
        logger.exception("Local classification failed. Using palette.")
        return None
    finally:
        _SLOT.release()
