"""Manual install only. Run with the server virtual environment."""

import hashlib
import json
import sys
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import urlopen

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.kb.taxonomy import SHAPES

DEST = ROOT / "var" / "clip"
REV = "d15189d7028b43f1d3e65039190477f6af591c2a"
BASE = f"https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/{REV}"
VISION = "583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299"
TEXT = "73baab855d406190da9faa498cfedf65f15cf309f4cc7385b7b032e6d08e5c3a"
NAMES = {
    "coat_long": "long overcoat",
    "trench": "trench coat",
    "bomber": "bomber jacket",
    "puffer": "puffer jacket",
    "shacket": "shirt jacket",
    "tee": "t-shirt",
    "shirt": "button down shirt",
    "turtleneck": "turtleneck sweater",
    "polo": "polo shirt",
    "wide_trousers": "wide leg trousers",
    "slim_trousers": "slim fit trousers",
    "pumps": "high heel pumps",
    "mary_janes": "mary jane shoes",
    "derby": "derby shoes",
}


def download(folder: Path, name: str, digest: str = "") -> Path:
    path = folder / Path(name).name
    print(f"Downloading {name}", flush=True)
    with urlopen(f"{BASE}/{name}", timeout=90) as response, path.open("wb") as out:
        copyfileobj(response, out)
    with path.open("rb") as stream:
        if digest and hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch for {name}")
    return path


def encoder(path: Path) -> ort.InferenceSession:
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    return ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


def label_vectors(folder: Path) -> dict:
    labels = [
        (cat, key, NAMES.get(key, key.replace("_", " ")))
        for cat, keys in SHAPES.items()
        for key in keys
    ]
    labels.extend(
        ("onepiece", f"{size}_dress", f"{size} dress") for size in ("mini", "midi", "maxi")
    )
    labels.extend(
        (cat, "other", name)
        for cat, names in {
            "bag": ["handbag", "backpack", "shoulder bag", "tote bag"],
            "accessory": ["hat", "belt", "scarf", "sunglasses", "jewelry", "watch"],
        }.items()
        for name in names
    )
    tokenizer = Tokenizer.from_file(str(download(folder, "tokenizer.json")))
    tokenizer.enable_padding(pad_id=49407, pad_token="<|endoftext|>")
    model = encoder(download(folder, "onnx/text_model_quantized.onnx", TEXT))
    prompts = [f"a product photo of {name}" for _, _, name in labels]
    for template in (
        "a photo of a person wearing a top with {}",
        "a product photo of a shirt with {}",
    ):
        prompts.extend(
            template.format(s) for s in ("short sleeves", "long sleeves", "no sleeves, sleeveless")
        )
    # Encode these separately to preserve the shape and sleeve index across upgrades.
    attributes = {}
    for key, words in {
        "pattern": ("solid color", "striped", "plaid", "graphic print", "floral"),
        "collar": ("suit lapels", "hood", "round collar", "a turtleneck", "a v neckline"),
    }.items():
        texts = [
            template.format(word)
            for template in (
                "a photo of a person wearing {} clothing",
                "a fashion photo of {}",
                "a close up of {}",
            )
            for word in words
        ]
        attrs = encode_prompts(model, tokenizer, texts)
        attributes[key] = attrs.reshape(3, len(words), 512).tolist()
    vectors = encode_prompts(model, tokenizer, prompts)
    return {
        "labels": [row[:2] for row in labels],
        "vectors": vectors[: len(labels)].tolist(),
        "sleeves": vectors[len(labels) :].reshape(2, 3, 512).tolist(),
        "attributes": attributes,
    }


def encode_prompts(
    model: ort.InferenceSession, tokenizer: Tokenizer, prompts: list[str]
) -> np.ndarray:
    batch = tokenizer.encode_batch(prompts)
    inputs = {
        "input_ids": np.array([x.ids for x in batch], dtype=np.int64),
        "attention_mask": np.array([x.attention_mask for x in batch], dtype=np.int64),
    }
    vectors = model.run(["text_embeds"], {x.name: inputs[x.name] for x in model.get_inputs()})[0]
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if vectors.shape != (len(prompts), 512) or not np.isfinite(norms).all() or norms.min() <= 0:
        raise ValueError("Invalid text embeddings")
    return vectors / norms


def main() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DEST) as tmp:
        folder = Path(tmp)
        data = json.dumps(label_vectors(folder), separators=(",", ":")).encode()
        index = folder / "labels.json"
        index.write_bytes(hashlib.sha256(data).hexdigest().encode() + b"\n" + data)
        vision = download(folder, "onnx/vision_model_quantized.onnx", VISION)
        pixels = np.zeros((1, 3, 224, 224), dtype=np.float32)
        output = encoder(vision).run(["image_embeds"], {"pixel_values": pixels})[0]
        if output.shape != (1, 512) or not np.isfinite(output).all():
            raise ValueError("Invalid image embedding")
        vision.replace(DEST / "vision.onnx")
        index.replace(DEST / "labels.json")
    print(f"Installed in {DEST}. Restart the server.")


if __name__ == "__main__":
    main()
