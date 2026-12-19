import calendar
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

from sqlalchemy import bindparam, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.kb.index import chunk_data
from app.kb.search import distance, includes, same_script
from app.kb.taxonomy import GRADE_WEIGHT, GRADES, normalize
from app.kb.views import Views

STOP_WORDS = {"穿搭", "风格", "同款", "平替", "什么", "怎么", "哪些", "一下", "造型"}
DATE_PATTERN = re.compile(
    r"(?:(\d{4})\s*(?:年\s*|[-/]))?(\d{1,2})\s*(?:月\s*|[-/])(\d{1,2})\s*日?"
)
MONTH_PATTERN = re.compile(r"(\d{4})\s*年\s*(\d{1,2})\s*月")
DATE_HINT = re.compile(
    r"昨天|前天|今天|上周|\d{1,2}\s*月\s*\d{1,2}|\d{4}[-/]\d|" + MONTH_PATTERN.pattern
)
LOOK_SCOPES: dict[str, tuple[str, set[str], set[str]]] = {
    "机场": ("airport", {"airport"}, {"airport"}),
    "航站楼": ("airport", {"airport"}, {"airport"}),
    "秀场": ("runway", {"runway"}, {"runway"}),
    "时装周": ("runway", {"runway"}, {"runway"}),
    "大秀": ("runway", {"runway"}, {"runway"}),
    "舞台": ("stage", {"stage"}, set()),
    "演唱会": ("concert", {"concert", "stage"}, {"tour", "tour_stop"}),
    "巡演": ("concert", {"concert", "stage"}, {"tour", "tour_stop"}),
    "音乐节": ("concert", {"concert", "stage"}, {"tour", "tour_stop"}),
    "见面会": ("stage", set(), {"fan_meeting"}),
    "live tour": ("concert", {"concert", "stage"}, {"tour", "tour_stop"}),
    "fan meeting": ("stage", set(), {"fan_meeting"}),
}
LOOK_SCOPE_PATTERN = re.compile("|".join(LOOK_SCOPES), re.IGNORECASE)
# References such as 同一场 need to leave the previous event in scope.
TOUR_STOP_HINT = (
    r"[\u3400-\u9fff]{2,4}"
    r"(?:(?<![机现市商广球操职片这那哪每全本上下登出入退一])场(?![合景所面地])"
    r"|(?<![网车铁驿基航油电一])站)"
)
NAMED_EVENT_HINT = re.compile(r"场次|" + TOUR_STOP_HINT)
LOCATION_PREFIX = re.compile(
    r"(?:在|于|\d{1,2}\s*[日号]|\d{4}[-/]\d{1,2}[-/]\d{1,2}\s*)"
    r"([\u3400-\u9fff]{2,18})$"
)
RELATED_TYPES = {
    "tour": {"tour_stop", "fan_meeting", "music_video"},
    "tour_stop": {"tour", "fan_meeting", "music_video"},
    "fan_meeting": {"tour_stop", "tour", "music_video"},
}


@dataclass(frozen=True)
class AliasEntry:
    entity_id: str
    alias: str
    key: str
    method: str
    requires_context: bool


@dataclass
class Resolution:
    matches: dict[str, str] = field(default_factory=dict)
    ambiguities: list[str] = field(default_factory=list)
    competing: list[str] = field(default_factory=list)
    matched_terms: list[str] = field(default_factory=list)

    def kind(self, prefix: str) -> list[str]:
        return [key for key in self.matches if key.startswith(prefix + ":")]


def alias_entries(v: Views) -> list[AliasEntry]:
    entries = []
    for key, data in v.s.records.items():
        if key.startswith("look:") and key not in v.looks:
            continue
        title = data.get("name") or data["title"]
        entries.append(AliasEntry(key, title, normalize(title), "exact", False))
        if v.s.fact(key, "/name_zh"):
            name = data["name_zh"]
            entries.append(AliasEntry(key, name, normalize(name), "alias", False))
        for row in data.get("aliases", []):
            alias = row if isinstance(row, str) else row["value"]
            norm = normalize(alias)
            context = isinstance(row, dict) and row["requires_context"]
            entries.append(
                AliasEntry(
                    key,
                    alias,
                    norm,
                    "alias",
                    context or bool(re.fullmatch(r"[a-z0-9]{1,2}", norm)),
                )
            )
    return entries


def plausible_context(v: Views, key: str, keys: set[str], date_hint: bool) -> bool:
    if key in keys:
        return True
    if key.startswith("person:"):
        group = v.person(key)["group"]
        return bool(group and group["id"] in keys)
    if key.startswith("event:"):
        event = v.event(key)
        if event["parent_event"] and event["parent_event"]["id"] in keys:
            return True
        return (
            date_hint
            or any(ref["id"] in keys for ref in event["people"])
            or any(
                ref["id"].startswith("group:")
                and any(
                    (group := v.person(person)["group"]) and group["id"] == ref["id"]
                    for person in keys
                    if person.startswith("person:")
                )
                for ref in event["people"]
            )
        )
    return False


def resolve(v: Views, query: str, prior: dict | None = None) -> Resolution:
    full = normalize(query)
    result = Resolution()
    entries = alias_entries(v)
    exact = [
        entry
        for entry in entries
        if includes(full, entry.key)
        and not (entry.entity_id.startswith("event:") and entry.key in LOOK_SCOPES)
    ]
    available = {entry.entity_id for entry in exact if not entry.requires_context}
    if prior:
        available.update(
            val
            for field in ("person_id", "group_id", "event_id", "brand_id")
            if (val := prior.get(field)) in v.s.records
        )
    eligible = [entry for entry in exact if not entry.requires_context]
    contextual = [entry for entry in exact if entry.requires_context]
    for _ in range(2):
        for entry in contextual:
            if entry not in eligible and plausible_context(
                v, entry.entity_id, available, bool(DATE_HINT.search(query))
            ):
                eligible.append(entry)
                available.add(entry.entity_id)
    grouped: dict[str, list[AliasEntry]] = {}
    for entry in eligible:
        grouped.setdefault(entry.key, []).append(entry)
    occupied = []
    for key in sorted(grouped, key=len, reverse=True):
        start = full.find(key)
        end = start + len(key)
        # Full event titles can also name a participating group.
        rows = grouped[key]
        if any(start >= left and end <= right for left, right in occupied):
            rows = [
                entry
                for entry in rows
                if entry.entity_id.startswith(("person:", "group:"))
            ]
        if not rows:
            continue
        choices = {entry.entity_id for entry in rows}
        if len(choices) > 1:
            exact_choices = {
                entry.entity_id for entry in rows if entry.method == "exact"
            }
            scoped_choices = {
                key
                for key in choices
                if plausible_context(v, key, available - choices, False)
            }
            choices = exact_choices or scoped_choices or choices
        if len(choices) != 1:
            result.competing.extend(sorted(choices))
            continue
        chosen = choices.pop()
        match = min(
            (entry for entry in rows if entry.entity_id == chosen),
            key=lambda entry: (entry.requires_context, entry.method != "exact"),
        )
        result.matches.setdefault(
            chosen, "contextual" if match.requires_context else match.method
        )
        result.matched_terms.append(key)
        occupied.append((start, end))
    for entry in contextual:
        if entry not in eligible and entry.entity_id not in result.matches:
            result.ambiguities.append(entry.entity_id)
    # An event-specific query may name both its subevent and the enclosing tour.
    for key in result.kind("event"):
        event = v.event(key)
        if event["parent_event"]:
            parent = event["parent_event"]["id"]
            result.matches.setdefault(parent, "contextual")
    fuzzy_entities(v, full, result, entries, available)
    result.competing = list(
        dict.fromkeys(key for key in result.competing if key not in result.matches)
    )
    result.ambiguities = list(
        dict.fromkeys(
            key
            for key in result.ambiguities + result.competing
            if key not in result.matches
        )
    )
    return result


def fuzzy_entities(
    v: Views,
    query: str,
    result: Resolution,
    entries: list[AliasEntry],
    context: set[str],
) -> None:
    if result.kind("person") or result.kind("brand") or result.kind("topic"):
        return
    tokens = re.findall(r"[a-z0-9]{3,}|[\u3400-\u9fff]+|[\uac00-\ud7a3]+", query)
    candidates = {}
    inspected = 0
    for entry in entries:
        if (
            not entry.entity_id.startswith(("person:", "brand:", "topic:"))
            or entry.requires_context
            or not 3 <= len(entry.key) <= 30
        ):
            continue
        target = entry.key
        latin = bool(re.fullmatch(r"[a-z0-9 ]+", target))
        near = []
        for token in tokens:
            if latin:
                if abs(len(token) - len(target)) <= 1:
                    near.append(token)
            elif len(token) >= len(target) - 1:
                for length in range(max(3, len(target) - 1), len(target) + 2):
                    near.extend(
                        token[i : i + length] for i in range(len(token) - length + 1)
                    )
        near = [
            token
            for token in near
            if (token[0] == target[0] or token[-1] == target[-1])
            and same_script(token, target)
        ]
        if not near:
            continue
        inspected += 1
        if inspected > 50:
            break
        best = min(distance(token, target) for token in near)
        if best != 1:
            continue
        scoped = plausible_context(v, entry.entity_id, context, False)
        candidates[entry.entity_id] = scoped
    scoped = [key for key, is_scoped in candidates.items() if is_scoped]
    if len(scoped) == 1:
        result.matches[scoped[0]] = "fuzzy"
    elif candidates:
        result.ambiguities.extend(sorted(scoped or candidates))
        if len(scoped) >= 2:
            result.competing.extend(sorted(scoped))


def explicit_dates(
    query: str, today: date, years: set[int]
) -> tuple[str | None, str | None]:
    relative = {"今天": 0, "昨天": 1, "前天": 2}
    for key, days in relative.items():
        if key in query:
            value = (today - timedelta(days=days)).isoformat()
            return value, value
    if "上周" in query:
        start = today - timedelta(days=today.weekday() + 7)
        return start.isoformat(), (start + timedelta(days=6)).isoformat()
    dates = []
    for match in DATE_PATTERN.finditer(query):
        year, month, day = match.groups()
        if not year and len(years) != 1:
            return None, None
        try:
            dates.append(
                date(int(year) if year else next(iter(years)), int(month), int(day))
            )
        except ValueError:
            return None, None
    if dates:
        return min(dates).isoformat(), max(dates).isoformat()
    if match := MONTH_PATTERN.search(query):
        year, month = map(int, match.groups())
        if 1 <= year <= 9999 and 1 <= month <= 12:
            return (
                date(year, month, 1).isoformat(),
                date(year, month, calendar.monthrange(year, month)[1]).isoformat(),
            )
    return None, None


def look_scope(query: str) -> str | None:
    match = LOOK_SCOPE_PATTERN.search(query)
    return match.group().lower() if match else None


def query_location(v: Views, query: str, scope_word: str | None) -> str | None:
    if not scope_word:
        return None
    prefix = query.lower().split(scope_word, 1)[0].rstrip()
    if scope_word in {"机场", "航站楼", "演唱会", "音乐节", "见面会"} and (
        match := LOCATION_PREFIX.search(prefix)
    ):
        return normalize(match[1])
    # Place names next to the event cue are distinct from travel destinations.
    places = {
        normalize(place)
        for key in v.s.of("event")
        for field in ("city", "venue")
        if (place := v.event(key)[field])
    }
    for place in sorted(places, key=lambda place: (-len(place), place)):
        if normalize(prefix).endswith(place):
            return place
    return None


def matches_location(
    event: dict | None, location: str | None, scope_word: str | None
) -> bool:
    if location is None:
        return True
    if not event:
        return False
    city, venue = (normalize(event[field] or "") for field in ("city", "venue"))
    if location in {city, venue, city + venue}:
        return True
    if scope_word in {"机场", "航站楼"} and venue.endswith(normalize(scope_word)):
        terminal = venue.removesuffix(normalize(scope_word)).removesuffix("国际")
        return location in (terminal, city + terminal)
    return False


def matches_look_scope(
    v: Views, look: dict, scope_word: str | None, location: str | None
) -> bool:
    event = v.event(look["event_id"]) if look["event_id"] else None
    if not matches_location(event, location, scope_word):
        return False
    if not scope_word:
        return True
    _, scenes, types = LOOK_SCOPES[scope_word]
    return look["scene"] in scenes or bool(event and event["event_type"] in types)


def recent_looks(v: Views, looks: list[dict]) -> list[dict]:
    def recency(look: dict) -> tuple[bool, str]:
        if look["date"]:
            return True, look["date"]
        identity = v.s.fact(look["id"], "/identity")
        published = [
            source["published_at"][:10]
            for source in v.s.resolve(identity["citation_ids"])
            if source["published_at"]
        ]
        return False, min(published, default="")

    return sorted(looks, key=recency, reverse=True)


def search_phrases(query: str, recognized: list[str]) -> list[str]:
    value = normalize(query)
    for word in sorted(set(recognized).union(STOP_WORDS), key=len, reverse=True):
        value = value.replace(word, " ")
    for word in (
        "丝绒",
        "红色",
        "黑色",
        "露肩",
        "大衣",
        "长靴",
        "短裙",
        "风衣",
        "皮革",
        "针织",
    ):
        value = value.replace(word, f" {word} ")
    return list(dict.fromkeys(word for word in value.split() if 2 <= len(word) <= 60))[
        :8
    ]


def fused(lists: list[tuple[list[str], float]]) -> dict[str, float]:
    result: dict[str, float] = {}
    total = sum(weight for rows, weight in lists if rows)
    if not total:
        return result
    for rows, weight in lists:
        for rank, key in enumerate(rows, 1):
            result[key] = result.get(key, 0) + 61 * weight / total / (60 + rank)
    return result


def lexical(
    db: Session,
    v: Views,
    keys: set[str],
    terms: list[str],
) -> dict[str, float]:
    if not keys or not terms:
        return {}
    long, short = (
        [term for term in terms if len(term) >= 3],
        [term for term in terms if len(term) == 2],
    )
    fts = []
    if long and db.get_bind().dialect.name == "sqlite":
        query = " OR ".join('"' + term.replace('"', '""') + '"' for term in long)
        statement = text(
            "SELECT entity_id FROM kb_chunks_fts JOIN kb_chunks "
            "ON kb_chunks_fts.rowid=kb_chunks.row_id "
            "WHERE kb_chunks_fts MATCH :q AND entity_id IN :keys "
            "ORDER BY bm25(kb_chunks_fts,4,2,1),entity_id LIMIT 60"
        ).bindparams(bindparam("keys", expanding=True))
        try:
            fts = list(db.scalars(statement, {"q": query, "keys": sorted(keys)}))
        except OperationalError as exc:
            if "no such table" not in str(exc):
                raise
    postings: list[str] = []
    if short:
        postings = list(
            db.scalars(
                text(
                    "SELECT entity_id FROM kb_short_terms JOIN kb_chunks USING(row_id) "
                    "WHERE term IN :terms AND entity_id IN :keys GROUP BY entity_id "
                    "ORDER BY count(*) DESC, sum(field_mask) DESC, entity_id LIMIT 60"
                ).bindparams(
                    bindparam("terms", expanding=True),
                    bindparam("keys", expanding=True),
                ),
                {"terms": short, "keys": sorted(keys)},
            )
        )
    if not fts and long:
        ranked = []
        for key in sorted(keys)[:2000]:
            title, alternate, body, _, _ = chunk_data(v.s, v, key)
            weight = sum(
                bit
                for value, bit in ((title, 4), (alternate, 2), (body, 1))
                for term in long
                if term in normalize(value)
            )
            if weight:
                ranked.append((-weight, key))
        fts = [key for _, key in sorted(ranked)[:60]]
    return fused([(fts, 0.8), (postings, 0.2)])


def rank_looks(
    db: Session,
    v: Views,
    candidates: list[dict],
    terms: list[str],
    half_life: int,
) -> list[dict]:
    scores = lexical(db, v, {look["id"] for look in candidates}, terms)
    ranked = []
    for look in candidates:
        date_value = look["date"]
        if not date_value:
            ids = v.s.fact(look["id"], "/identity")["citation_ids"]
            published = [
                c["published_at"][:10] for c in v.s.resolve(ids) if c["published_at"]
            ]
            date_value = min(published, default=None)
        age = (
            max(0, (v.s.now.date() - date.fromisoformat(date_value)).days)
            if date_value
            else None
        )
        recent = 2 ** (-age / half_life) if age is not None else 0.0
        evidence = GRADE_WEIGHT[look["verification"]]
        score = (
            scores.get(look["id"], 0.55 if scores else 1.0)
            * (0.85 + 0.15 * recent)
            * (0.55 + 0.45 * evidence)
        )
        ranked.append(
            (
                (
                    -score,
                    -GRADES[look["verification"]],
                    -date.fromisoformat(date_value).toordinal() if date_value else 0,
                    look["id"],
                ),
                look,
            )
        )
    return [look for _, look in sorted(ranked, key=lambda row: row[0])]
