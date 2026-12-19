"""Optional Taobao Alliance search. Only reviewed search terms leave WeMuse."""

import hmac
import os
import re
from datetime import datetime, timedelta, timezone
from typing import Literal

import httpx
from pydantic import HttpUrl, ValidationError

from app.errors import AppError
from app.kb.shopping import SearchRequest, search_terms

METHOD = "taobao.tbk.dg.material.optional.upgrade"
ENDPOINT = "https://eco.taobao.com/router/rest"
CST = timezone(timedelta(hours=8))


class TaobaoRequest(SearchRequest):
    kind: Literal["precise", "broad"]


def credentials() -> tuple[str, str, str] | None:
    key = os.getenv("WEMUSE_TBK_APP_KEY", "").strip()
    secret = os.getenv("WEMUSE_TBK_APP_SECRET", "").strip()
    zone = os.getenv("WEMUSE_TBK_ADZONE_ID", "").strip()
    if key and secret and re.fullmatch("[1-9][0-9]{0,19}", zone):
        return key, secret, zone
    return None


def form(
    body: TaobaoRequest, key: str, secret: str, zone: str, hint: str | None = None
) -> dict[str, str]:
    terms = search_terms(body, hint)
    params = {
        "method": METHOD,
        "app_key": key,
        "timestamp": datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S"),
        "format": "json",
        "v": "2.0",
        "sign_method": "hmac",
        "adzone_id": zone,
        "q": terms[0 if body.kind == "precise" else -1]["text"],
        "page_size": "20",
    }
    if body.budget_cny:
        params["end_price"] = str(body.budget_cny)
    # TOP calls its HMAC-MD5 protocol "hmac".
    message = "".join(k + v for k, v in sorted(params.items()))
    params["sign"] = hmac.new(secret.encode(), message.encode(), "md5").hexdigest().upper()
    return params


def trusted_url(raw: object, hosts: tuple[str, ...]) -> str | None:
    if not isinstance(raw, str) or not raw or len(raw) > 2048:
        return None
    raw = "https:" + raw if raw.startswith("//") else raw
    try:
        url = HttpUrl(raw)
    except ValidationError:
        return None
    if url.scheme != "https" or url.username or url.password or url.port != 443:
        return None
    if not url.host or not any(url.host == h or url.host.endswith("." + h) for h in hosts):
        return None
    return str(url)


def products(payload: dict, budget: int | None) -> list[dict]:
    root = payload["tbk_dg_material_optional_upgrade_response"]
    if root.get("total_results") == 0:
        return []
    rows = root["result_list"]["map_data"]
    if not isinstance(rows, list):
        raise TypeError("invalid result list")
    found = []
    seen = set()
    for item in rows[:20]:
        try:
            info = item["item_basic_info"]
            title = info["title"].strip()
            price = str(item["price_promotion_info"]["zk_final_price"])
            url = trusted_url(item["publish_info"]["click_url"], ("taobao.com", "tmall.com"))
            key = item.get("item_id") or url
            if (
                not isinstance(key, (int, str))
                or not url
                or key in seen
                or not 1 <= len(title) <= 160
            ):
                continue
            if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,2})?", price):
                continue
            amount = float(price)
            if amount <= 0 or (budget and amount > budget):
                continue
            seen.add(key)
            found.append(
                {
                    "title": title,
                    "price_cny": amount,
                    "url": url,
                    "image_url": trusted_url(info.get("pict_url"), ("alicdn.com",)),
                }
            )
        except (KeyError, TypeError, AttributeError):
            continue
        if len(found) == 8:
            break
    return found


def lookup(body: TaobaoRequest, hint: str | None = None) -> list[dict]:
    config = credentials()
    if not config:
        raise AppError(503, "taobao_disabled", "暂未连接淘宝联盟。")
    try:
        with httpx.Client(timeout=4.0) as client:
            response = client.post(ENDPOINT, data=form(body, *config, hint=hint))
            response.raise_for_status()
            return products(response.json(), body.budget_cny)
    except (
        httpx.HTTPError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        RecursionError,
    ) as exc:
        raise AppError(502, "taobao_unavailable", "淘宝联盟暂时不可用，请稍后再试。") from exc
