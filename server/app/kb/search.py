import re

from app.kb.projection import HREFS, aliases
from app.kb.taxonomy import normalize
from app.kb.views import Views

LATIN = re.compile(r"[a-z0-9]")


def includes(text: str, alias: str) -> bool:
    if not alias:
        return False
    start = r"(?<![a-z0-9])" if LATIN.fullmatch(alias[0]) else ""
    end = r"(?![a-z0-9])" if LATIN.fullmatch(alias[-1]) else ""
    return bool(re.search(start + re.escape(alias) + end, text))


def distance(a: str, b: str) -> int:
    previous = list(range(len(b) + 1))
    older = previous
    for i, left in enumerate(a, 1):
        row = [i]
        for j, right in enumerate(b, 1):
            cost = min(row[-1] + 1, previous[j] + 1, previous[j - 1] + (left != right))
            if i > 1 and j > 1 and left == b[j - 2] and a[i - 2] == right:
                cost = min(cost, older[j - 2] + 1)
            row.append(cost)
        older, previous = previous, row
    return previous[-1]


def same_script(a: str, b: str) -> bool:
    def script(value: str) -> str | None:
        for label, pattern in (
            ("latin", r"[a-z0-9 ]+"),
            ("han", r"[\u3400-\u9fff]+"),
            ("ko", r"[\uac00-\ud7a3 ]+"),
        ):
            if re.fullmatch(pattern, value):
                return label
        return None

    return (kind := script(a)) is not None and kind == script(b)


def names(views: Views, key: str) -> list[str]:
    data = views.s.records[key]
    result = [data.get("name") or data["title"]]
    if views.s.fact(key, "/name_zh"):
        result.append(data["name_zh"])
    return result + aliases(data)


def suggest(views: Views, q: str, kind: str | None, limit: int) -> list[dict]:
    needle = normalize(q)
    if not needle:
        return []
    found = []
    for key in views.s.records:
        entity = views.s.ref(key)
        group = entity["kind"]
        if (kind and group != kind) or (group == "look" and key not in views.looks):
            continue
        best = None
        for i, value in enumerate(names(views, key)):
            alias = normalize(value)
            if alias == needle:
                rank, match = (0 if i == 0 else 1), "exact"
            elif alias.startswith(needle):
                rank, match = 2, "prefix"
            elif (
                3 <= len(needle) <= 40
                and abs(len(needle) - len(alias)) <= 1
                and same_script(needle, alias)
                and distance(needle, alias) <= 1
            ):
                rank, match = 3, "fuzzy"
            else:
                continue
            candidate = (rank, i, value, match)
            if best is None or candidate < best:
                best = candidate
        if best is None:
            continue
        rank, i, value, match = best
        subtitle = None
        if group == "event":
            event = views.event(key)
            subtitle = (
                " · ".join(filter(None, (event["city"], event["date_start"]))) or None
            )
        elif group == "person" and (parent := views.person(key)["group"]):
            subtitle = parent["label"]
        elif group == "look":
            subtitle = views.looks[key]["event_label"]
        found.append(
            (
                (rank, normalize(entity["label"]), key),
                {
                    **entity,
                    "subtitle": subtitle,
                    "matched_alias": value if i else None,
                    "match": match,
                    "href": f"/{HREFS[group]}/{key.split(':', 1)[1]}",
                    "citation_ids": views.s.fact(key, "/identity")["citation_ids"],
                },
            )
        )
    return [row for _, row in sorted(found, key=lambda pair: pair[0])[:limit]]
