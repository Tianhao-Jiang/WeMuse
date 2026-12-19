"""Rank only provider-returned pages. A matching title is a clue, not proof."""

import re
from urllib.parse import parse_qsl, unquote

from pydantic import HttpUrl, ValidationError

from app.kb.shopping import COLORS, SearchRequest

TERMS = {
    "灰色": "gr[ae]y|charcoal|anthracite",
    "黑色": "black|noir|schwarz",
    "白色": "white|ivory",
    "蓝色": "blue",
    "米色": "beige|ecru|stone|sand",
    "棕色": "brown|chocolate|camel",
    "金色": "gold",
    "银色": "silver",
    "卡其色": "khaki",
    "藏蓝色": "navy",
    "浅蓝色": "light blue|sky blue",
    "紫色": "purple|violet|lilac",
    "黄色": "yellow",
    "橙色": "orange",
    "酒红色": "burgundy|wine",
    "绿色": "green",
    "红色": "red",
    "粉色": "pink",
    "T恤": r"t[\s-]?shirts?|tees?",
    "上装": r"tops?|tanks?|blouses?|vests?|shirts?|bodysuits?",
    "背心": r"tanks?|vests?|sleeveless tops?",
    "连衣裙": "dress(?:es)?|gowns?",
    "水洗": r"(?:acid |mineral |vintage )?wash(?:ed)?|faded",
    "压字": r"emboss(?:ed|ing)?|raised logo|puff print",
    "扭结": r"twist(?:ed)?|knot(?:ted)?",
    "收腰": r"fitted waist|cinched|waisted|waist defining",
    "短袖": r"short ?sleeve[sd]?",
    "长袖": r"long ?sleeve[sd]?",
    "无袖": r"sleeveless|tank",
    "圆领": r"(?:crew|round) ?neck",
    "牛仔夹克": r"denim jackets?|jean jackets?",
    "长大衣": r"overcoats?|long coats?",
    "皮夹克": "leather jackets?",
}
COLOR_FAMILIES = ({"蓝色", "浅蓝色", "藏蓝色"}, {"红色", "酒红色"})
SLEEVES = {"长袖", "短袖", "无袖"}
THUMBNAIL = re.compile(
    r"https://(?:serpapi\.com/searches/[a-f0-9]+/images/[a-f0-9]+\.(?:jpe?g|png|webp)"
    r"|encrypted-tbn[0-9]\.gstatic\.com/images\?q=tbn:[\w:=-]+(?:&[\w=-]+)*)"
)


def mentions(term: str, text: str) -> bool:
    if term.casefold() in text.casefold() or (term == "上装" and "上衣" in text):
        return True
    pattern = TERMS.get(term)
    return bool(pattern and re.search(rf"\b(?:{pattern})\b", text.replace("-", " "), re.IGNORECASE))


def product_link(row: dict) -> HttpUrl | None:
    try:
        url = HttpUrl(row.get("url", ""))
    except (ValidationError, TypeError):
        return None
    domain = url.host or ""
    path = unquote(url.path or "/").lower().rstrip("/")
    if (
        url.scheme != "https"
        or url.username
        or url.password
        or url.port != 443
        or "." not in domain
        or not domain[-1].isalpha()
        or domain.endswith((".local", ".localhost", ".internal"))
        or domain != row.get("domain", domain)
        or not path
        or path.endswith((".pdf", ".zip", ".exe", ".dmg", ".jpg", ".png", ".webp"))
        or "download=" in (url.query or "").lower()
        or re.search(r"/(?:search|category|categories|blogs?|tags?|news)(?:/|$)", path)
        or ("/collections/" in path and "/products/" not in path)
    ):
        return None
    return url


def compact(text: str) -> str:
    return re.sub(r"[\W_]", "", text.casefold())


def conflicts(color: str | None, details: list[str], text: str) -> bool:
    if color and not mentions(color, text):
        family = next((group for group in COLOR_FAMILIES if color in group), {color})
        if any(mentions(c, text) for c in COLORS if c not in family):
            return True
    sleeve = SLEEVES.intersection(details)
    return bool(sleeve and any(mentions(s, text) for s in SLEEVES - sleeve))


def product_keys(url: HttpUrl, title: str) -> set[tuple[str, str, str]]:
    # Retain query-only product IDs while ignoring trackers and locale folders.
    host = (url.host or "").removeprefix("www.")
    path = re.sub(r"^/(?:[a-z]{2}(?:-[a-z]{2})?/)+", "/", url.path.lower())
    ids = [
        (k, v)
        for k, v in parse_qsl(url.query or "")
        if k.lower() in {"id", "pid", "sku", "product_id"}
    ]
    keys = {(host, "path", path.rstrip("/") + str(ids))}
    name = re.sub(r"^shop\s+", "", title.casefold())
    name = re.split(r"\s+[|–]\s+", name)[0]
    store = re.sub(r"^(?:[a-z]{2}|roe|global)\.", "", host).split(".")[0]
    name = name.removesuffix(" on " + store)
    if len(compact(name)) > 12:
        keys.add((store, "title", compact(name)))
    # Long product titles often reappear on comparison sites with the brand or color moved.
    words = set(re.findall(r"[a-z0-9]+", name)) - {"with", "in", "the", "and", "for", "on"}
    if len(words) >= 7:
        keys.add(("*", "description", " ".join(sorted(words))))
    return keys


def rank(rows: list[dict], body: SearchRequest, brand: str | None) -> list[dict]:
    scored = []
    for row in rows:
        title = row.get("title")
        url = product_link(row)
        if not url or not isinstance(title, str) or not title.strip():
            continue
        title = " ".join(title.split())[:160]
        domain = url.host or ""
        # A brand in a snippet can refer to another product on the same page.
        if brand and not any(compact(brand) in compact(s) for s in (title, domain)):
            continue
        if re.search(
            r"\b(shop all|best \d+|top \d+|pre-owned|second hand)\b",
            title,
            re.IGNORECASE,
        ):
            continue
        context = title + " " + unquote(url.path or "").replace("-", " ")
        if body.label in TERMS and not mentions(body.label, context):
            continue
        if body.category == "top" and mentions("连衣裙", title):
            continue
        if conflicts(body.color, body.details, title):
            continue
        terms = [body.color, *body.details, body.label]
        matches = [t for t in terms if t and mentions(t, title)]
        points = len(matches) + sum(t in matches for t in ("压字", "水洗", "扭结"))
        thumbnail = row.get("thumbnail")
        if not isinstance(thumbnail, str) or not THUMBNAIL.fullmatch(thumbnail):
            thumbnail = None
        hit = {
            "domain": domain,
            "title": title,
            "url": str(url),
            "matches": matches,
            "thumbnail": thumbnail,
        }
        # Prefer the named shop over a syndicated copy on a price aggregator.
        first = re.match(r"[a-z0-9]{3,}\b", title.casefold())
        direct = bool(first and first[0] != "shop" and first[0] in domain.split("."))
        scored.append(((points, direct, bool(thumbnail)), product_keys(url, title), hit))

    seen = set()
    hits = []
    for _, keys, hit in sorted(scored, key=lambda x: x[0], reverse=True):
        if seen.isdisjoint(keys):
            hits.append(hit)
            seen.update(keys)
        if len(hits) == 6:
            break
    return hits
