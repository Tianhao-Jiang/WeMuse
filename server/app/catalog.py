import json
from pathlib import Path
from typing import get_args

from app.models import Category, Charter, Item, Reference, Slot, StyleKey, Tier

DATA = Path(__file__).parent / "data"
STYLES: tuple[StyleKey, ...] = get_args(StyleKey)
SLOTS: tuple[Slot, ...] = ("outer", "top", "bottom", "onepiece", "shoes")
TIERS: tuple[Tier, ...] = get_args(Tier)

SILHOUETTE_LABELS = {
    "oversized": "宽松",
    "relaxed": "放松",
    "straight": "直身",
    "fitted": "贴身",
    "a_line": "A 字",
    "wide": "宽摆",
    "cropped": "短截",
}


def read_json(name: str) -> list[dict] | dict:
    return json.loads((DATA / f"{name}.json").read_text())


TAXONOMY = read_json("taxonomy")
META = {key: TAXONOMY[key] for key in ("styles", "scenes", "evidence", "tiers")}
SLOT_LABELS = {entry["key"]: entry["label"] for entry in TAXONOMY["categories"]}
SHAPES: dict[Category, tuple[str, ...]] = {
    slot: tuple(entry["key"] for entry in shapes) for slot, shapes in TAXONOMY["shapes"].items()
}
SHAPE_LABELS = {
    entry["key"]: entry["label"] for shapes in TAXONOMY["shapes"].values() for entry in shapes
}
TEXTURE_LABELS = {entry["key"]: entry["label"] for entry in TAXONOMY["textures"]}
STYLE_LABELS = {entry["key"]: entry["label"] for entry in META["styles"]}
SCENE_LABELS = {entry["key"]: entry["label"] for entry in META["scenes"]}
ITEMS = {item.id: item for item in map(Item.model_validate, read_json("items"))}
BY_SLOT = {slot: tuple(item for item in ITEMS.values() if item.category == slot) for slot in SLOTS}
CHARTERS = {
    charter.series: charter for charter in map(Charter.model_validate, read_json("charters"))
}
REFERENCE_ROWS = {row["id"]: row for row in read_json("references")}
REFERENCES = {key: Reference.model_validate(row) for key, row in REFERENCE_ROWS.items()}
DECK_ROWS = read_json("muse_deck")
BREAKDOWN_ROWS = read_json("breakdowns")
