from fastapi import APIRouter

from app.catalog import CHARTERS, ITEMS, META
from app.engine.llm import provider
from app.models import Category, Charter, Item, StyleKey

VERSION = "0.1.0"
router = APIRouter(tags=["catalog"])


@router.get("/health")
def health() -> dict[str, str | bool]:
    return {"ok": True, "engine": "llm" if provider() else "rules", "version": VERSION}


@router.get("/meta")
def meta() -> dict:
    return META


@router.get("/items")
def items(category: Category | None = None, style: StyleKey | None = None) -> list[Item]:
    return [
        item
        for item in ITEMS.values()
        if (category is None or item.category == category)
        and (style is None or item.styles.get(style, 0) > 0)
    ]


@router.get("/charters")
def charters() -> list[Charter]:
    return [CHARTERS["urban_minimal"], CHARTERS["avant_romantic"]]
