"""Search by confirmed terms through a product image API using SerpApi."""

import os
from threading import BoundedSemaphore

import httpx

from app.errors import AppError
from app.kb.shopping import SearchRequest, search_terms
from app.kb.web_candidates import rank

_SLOT = BoundedSemaphore(2)


def enabled() -> bool:
    return os.getenv("WEMUSE_WEB_SEARCH") == "serpapi" and bool(
        os.getenv("WEMUSE_SERPAPI_KEY", "").strip()
    )


def image_search(query: str) -> list[dict]:
    # No image is uploaded. Use the API's product flag, never arbitrary original image URLs.
    params = {
        "engine": "google_images",
        "q": query,
        "hl": "zh-cn",
        "safe": "active",
        "api_key": os.environ["WEMUSE_SERPAPI_KEY"].strip(),
    }
    response = httpx.get("https://serpapi.com/search.json", params=params, timeout=10.0)
    response.raise_for_status()
    data = response.json()
    if (
        not isinstance(data, dict)
        or data.get("error")
        or not isinstance(data.get("images_results"), list)
    ):
        raise ValueError("Invalid image search response")
    return [
        {"title": r.get("title"), "url": r.get("link"), "thumbnail": r.get("thumbnail")}
        for r in data["images_results"][:100]
        if isinstance(r, dict) and r.get("is_product") is True
    ]


def lookup(body: SearchRequest, brand: str | None = None) -> list[dict]:
    if not enabled():
        raise AppError(503, "web_disabled", "暂未连接网页搜索。")
    if not _SLOT.acquire(blocking=False):
        raise AppError(429, "web_busy", "正在处理其他检索，请稍后再试。")
    try:
        query = search_terms(body, brand)[0]["text"]
        return rank(image_search(query), body, brand)
    except (ValueError, httpx.HTTPError):
        raise AppError(502, "web_unavailable", "网页检索暂时不可用，可直接去平台搜。") from None
    finally:
        _SLOT.release()
