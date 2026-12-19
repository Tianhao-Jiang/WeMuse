import re
from dataclasses import dataclass
from datetime import timedelta
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import Field, StringConstraints
from sqlalchemy.orm import Session

from app.kb.appearance import anchor_item, appearance, item_score, requested_item_label
from app.kb.dupes import alternatives, item_similarity, neighbors
from app.kb.projection import citation_ids, unique
from app.kb.recommendations import (
    RecommendationIntent,
    insert_recommendation,
    recommend_brands,
    rules_recommendation,
)
from app.kb.retrieval import (
    DATE_HINT,
    LOOK_SCOPES,
    NAMED_EVENT_HINT,
    RELATED_TYPES,
    TOUR_STOP_HINT,
    Resolution,
    explicit_dates,
    look_scope,
    matches_location,
    matches_look_scope,
    query_location,
    rank_looks,
    recent_looks,
    resolve,
    search_phrases,
)
from app.kb.schemas import StrictModel, StyleVec
from app.kb.search import includes
from app.kb.summary import Claim, rules_summary
from app.kb.taxonomy import (
    FORMAL_STYLE_WEIGHTS,
    GRADES,
    SCENES,
    STYLE_NAMES,
    WEIGHT,
    SceneKey,
    normalize,
    space_mixed_text,
)
from app.kb.trends import related_topics
from app.kb.views import Views, hot_queries
from app.kb.wear import item_wear, scene_summary, scene_wear, topic_wear, wear_it
from app.models import Item, Season

BUDGET = re.compile(
    r"(?:预算\s*[¥￥]?\s*(\d{1,6})|[¥￥]?\s*(\d{1,6})\s*(?:元|块)"
    r"(?:钱)?\s*(?:以内|以下|之内|内)|[¥￥]?\s*(\d{1,6})\s*以内)"
)
NO_BUDGET = re.compile(r"不限预算|预算不限|去掉预算|取消预算")
FOLLOWUP = re.compile(
    r"^(?:继续|再|这套|那套|同一场|这场|那场|同款|还有|换成|改成|预算|平替)"
)
RESELECT = re.compile(r"这套.*见面会|见面会那套|这套相关")
CITY_STOP = re.compile(rf"(?:{TOUR_STOP_HINT}|\b[a-z]+ stop\b|서울 공연)")
SCENE_REQUEST = re.compile(
    r"(?:该?穿什么好?|怎么穿|怎么搭|穿搭(?:推荐)?|(?P<suitable>穿的))$"
)
SCENE_MODIFIERS = re.compile(
    r"下周[一二三四五六日天]?|下个月|明天|后天|今天|今晚|周末|"
    r"第一次|初次|男生|女生|男士|女士|男朋友|女朋友|学生|上班族|"
    r"[春夏秋冬][天季]|K[ -]?pop|室内|室外|露天|想去|准备|想穿|要去|参加|去|看",
    re.IGNORECASE,
)
UNKNOWN_SUBJECT = re.compile(
    r"([\u3400-\u9fff]{2,4}?|[A-Za-z][A-Za-z' -]{1,30}?)"
    r"\s*(?=在|于|昨天|前天|今天|最近|上周|机场|秀场|演唱会|见面会)"
)
STYLE_TERMS = sorted(
    (
        (normalize(form), axis)
        for axis, name in STYLE_NAMES.items()
        for form in {name, name.removesuffix("风")}
    ),
    key=lambda term: (-len(term[0]), term[0]),
)
NO_RECOGNIZED_QUERY = "没认出要查的人物、品牌或潮流词。可以问某场演出穿了什么、某个牌子什么定位，或直接说场合。"
TARGET_FIELDS = ("category", "subcategory", "color", "material", "silhouette")
SEASON_MONTH = {"spring": 4, "summer": 7, "autumn": 10, "winter": 12}
SEASON_KEYS = {"春": "spring", "夏": "summer", "秋": "autumn", "冬": "winter"}
PLACE = r"(?:[\u3400-\u9fff]{2,12}|[a-z]{2,25})"
SEASON_WORD = r"[春夏秋冬][天季]"
DESTINATION_QUESTION = re.compile(
    rf"(?:{SEASON_WORD}{PLACE}|去{PLACE}|{PLACE}{SEASON_WORD})"
    r"(?:该?穿什么好?|怎么穿|怎么搭|穿搭(?:推荐)?)$"
)
STYLING_REQUEST = re.compile(
    r"穿什么|怎么穿|怎么搭|怎么配|穿搭|搭配|造型|选款|穿得|(?:穿|挑)一套"
)
FORMAL_OCCASION = re.compile(r"晚宴|宴会|婚礼|婚宴|喜宴|酒会")
FORMAL_MODIFIERS = re.compile(r"(?:朋友|同事|亲友)的?|(?:作为|做|当)?(?:宾客|来宾)")
BRAND_LIST_QUESTION = re.compile(
    r"(?:有哪些|有什么|有啥|哪些|什么|推荐)(?:适合[^，。！？?]{1,12}的)?(?:牌子|品牌)"
    r"|(?:牌子|品牌)(?:有哪些|有什么|推荐)"
)
INNER_LAYER_REQUEST = re.compile(r"里面|里边|内搭|叠穿")
MISSING_EVIDENCE = {"no_exact_evidence", "partial_evidence", "no_results"}
EVENT_RECOMMENDATION_SCENE = {
    "tour": "concert",
    "tour_stop": "concert",
    "fan_meeting": "stage",
}


class AskProfile(StrictModel):
    budget_cny: Annotated[int, Field(ge=1, le=100_000)] | None = None
    scene: SceneKey | None = None
    style_weights: StyleVec | None = None
    city: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=32)] | None
    ) = None
    height_cm: Annotated[int, Field(ge=80, le=240)] | None = None
    fit_preference: Literal["relaxed", "regular", "fitted"] | None = None


class AskRequest(StrictModel):
    query: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
    ]
    thread_id: Annotated[UUID, Field(strict=False)] | None = None
    image_id: Annotated[UUID, Field(strict=False)] | None = None
    client_turn_id: Annotated[UUID, Field(strict=False)] | None = None
    profile: AskProfile | None = None


@dataclass(frozen=True)
class SceneRewrite:
    scene: SceneKey
    season: Season | None


@dataclass
class AnswerDraft:
    blocks: list[dict]
    state: dict
    summary_claims: list[Claim]
    recommendation: RecommendationIntent | None


def query_scene(query: str) -> str | None:
    scene_phrase = query.replace("上班族", "")
    explicit = [
        (scene_phrase.rfind(alias), key)
        for key, values in SCENES.items()
        for alias in values
        if alias in scene_phrase
    ]
    return max(explicit)[1] if explicit else "commute" if "上班族" in query else None


def use_profile(request: AskRequest, prior: dict, continuing: bool) -> dict:
    inherited = {
        key: prior.get(key) if continuing else None
        for key in ("budget_cny", "scene", "style_weights")
    }
    if request.profile:
        supplied = request.profile.model_dump(exclude_unset=True)
        inherited.update(
            {key: value for key, value in supplied.items() if key in inherited}
        )
    query = request.query
    if NO_BUDGET.search(query):
        inherited["budget_cny"] = None
    elif match := BUDGET.search(query):
        amount = int(next(value for value in match.groups() if value))
        if 0 < amount <= 100_000:
            inherited["budget_cny"] = amount
    if scene := query_scene(query):
        inherited["scene"] = scene
    return inherited


def is_scene_request(query: str, scene: str | None) -> bool:
    if not scene:
        return False
    phrase = normalize(query)
    if not (ask := SCENE_REQUEST.search(phrase)):
        return phrase in SCENES[scene]
    phrase = phrase[: ask.start()]
    if ask["suitable"]:
        if not (suitable := re.match(r"(?:有没有\s*)?适合", phrase)):
            return False
        phrase = phrase[suitable.end() :]
    phrase = phrase.replace("上班族", "")
    if scene == "party" and FORMAL_OCCASION.search(phrase):
        phrase = FORMAL_MODIFIERS.sub("", phrase)
    for word, _ in STYLE_TERMS:
        if includes(phrase, word):
            phrase = re.sub(re.escape(word) + r"\s*(?:风格|风)?", "", phrase)
    for word in sorted(SCENES[scene], key=len, reverse=True):
        phrase = phrase.replace(normalize(word), "")
    return not SCENE_MODIFIERS.sub("", phrase).strip()


def query_style(query: str) -> str | None:
    phrase = normalize(query)
    return next((axis for word, axis in STYLE_TERMS if includes(phrase, word)), None)


def scoped_events(
    v: Views, r: Resolution, query: str, scope_word: str | None, location: str | None
) -> tuple[str | None, list[str], bool]:
    found = r.kind("event") or [key for key in r.competing if key.startswith("event:")]
    if not found:
        return None, [], False
    direct = [v.event(key) for key in found]
    parents = {event["parent_event"]["id"] for event in direct if event["parent_event"]}
    leaves = [event for event in direct if event["id"] not in parents]
    if len(leaves) == 1:
        return leaves[0]["id"], [], False
    date_from, date_to = explicit_dates(
        query,
        v.s.now.astimezone(ZoneInfo("Asia/Shanghai")).date(),
        {int(row["date_start"][:4]) for row in leaves if row["date_start"]},
    )
    viable = [
        row["id"]
        for row in leaves
        if matches_location(row, location, scope_word)
        and (
            not date_from
            or (
                row["date_start"]
                and row["date_start"] <= date_to
                and row["date_end"] >= date_from
            )
        )
    ]
    if len(viable) == 1:
        return viable[0], [], False
    return None, viable, not viable


def entries(
    v: Views, resolution: Resolution, requested_event: str | None
) -> list[dict]:
    roles = {"person": "subject", "group": "group", "brand": "brand", "topic": "topic"}
    rows = []
    for key, method in resolution.matches.items():
        entity = v.s.ref(key)
        if not entity or entity["kind"] == "look":
            continue
        kind = entity["kind"]
        data = v.s.records[key]
        event = v.event(key) if kind == "event" else None
        name_zh = v.s.fact(key, "/name_zh")
        display_names = [data["name_zh"]] if name_zh else []
        display_names.extend(
            alias["value"]
            for alias in data["aliases"]
            if isinstance(alias, dict)
            and alias["kind"] in {"translation", "romanization"}
            and not alias["requires_context"]
        )
        timing = {
            field: event.get(field) if event else None
            for field in ("date_start", "date_end", "city", "venue")
        }
        rows.append(
            {
                "entity": entity,
                "aliases": [
                    name for name in unique(display_names) if name != entity["label"]
                ],
                "role": (
                    "requested_event" if key == requested_event else "parent_event"
                )
                if event
                else roles[kind],
                "match": method,
                **timing,
                "citation_ids": (
                    citation_ids(event)
                    if event
                    else citation_ids([v.s.fact(key, "/identity"), name_zh])
                ),
            }
        )
    order = {
        "subject": 0,
        "requested_event": 1,
        "parent_event": 2,
        "group": 3,
        "brand": 4,
        "topic": 5,
    }
    return sorted(rows, key=lambda row: order[row["role"]])


def related_looks(
    db: Session,
    v: Views,
    person_id: str | None,
    event_id: str | None,
    exact: list[dict],
    terms: list[str],
    *,
    single_day: bool = False,
) -> list[dict]:
    if not person_id:
        return []
    excluded = {look["id"] for look in exact}
    interval = (v.s.now.date() - timedelta(days=180)).isoformat()
    options = [
        look
        for look in v.looks.values()
        if look["person_id"] == person_id
        and look["id"] not in excluded
        and (look["event_id"] != event_id or single_day)
        and (
            (look["date"] or "") >= interval
            or (
                single_day
                and event_id
                and look["event_id"] == event_id
                and not look["date"]
                and (v.event(event_id)["date_start"] or "") >= interval
            )
        )
        and GRADES[look["verification"]] >= 2
    ]
    ranked = rank_looks(db, v, options, terms, 90)
    if event_id:
        event_type = v.s.records[event_id]["event_type"]
        compatible = RELATED_TYPES.get(event_type, {event_type})
        ranked.sort(
            key=lambda look: (
                v.s.records.get(look["event_id"], {}).get("event_type")
                not in compatible
            )
        )
    return ranked[:2]


def image_look_matches(v: Views, observations: list[dict]) -> list[dict]:
    scores = {}
    for observation in observations:
        colors = observation["colors"]
        target = {**observation, "color_hex": colors[0]["hex"] if colors else None}
        for key, look in v.looks.items():
            if GRADES[look["verification"]] < 2:
                continue
            score = max(item_similarity(target, item) for item in v.look_items[key])
            if score >= 0.65:
                scores[key] = max(score, scores.get(key, 0.0))
    return [
        v.looks[key] for key in sorted(scores, key=lambda key: (-scores[key], key))[:2]
    ]


def appearance_matches(
    v: Views, options: list[dict], target: dict
) -> tuple[dict[str, list[dict]], dict[str, int]]:
    items, scores = {}, {}
    for look in options:
        key = look["id"]
        matches = [
            (score, item)
            for item in v.look_items[key]
            if (score := item_score(target, item, look["title"]))
        ]
        if matches:
            matches.sort(
                key=lambda match: (match[0], WEIGHT[match[1]["category"]]),
                reverse=True,
            )
            items[key] = [item for _, item in matches]
            scores[key] = matches[0][0]
    return items, scores


def breakdown(v: Views, look: dict, match: str) -> dict:
    detail = v.look_detail(look["id"])
    facts = {
        field: detail[field] for field in ("look", "items", "styling_notes", "metrics")
    }
    return {
        "type": "look_breakdown",
        "match": match,
        **facts,
        "citation_ids": citation_ids(facts),
    }


def dupe(
    v: Views,
    item: dict,
    budget: int | None,
    look: dict | None,
    *,
    style_tags: list[str] | None = None,
) -> dict:
    return {
        "type": "dupes",
        "look_id": look["id"] if look else None,
        "item_id": item.get("id"),
        "target": {field: item[field] for field in TARGET_FIELDS},
        "alternatives": alternatives(
            v, item, budget, style_tags=look["style_tags"] if look else style_tags
        ),
    }


def status_note(
    code: str,
    message: str,
    scope: dict,
    candidates: list[dict] | None = None,
    citations: list[str] | None = None,
) -> dict:
    return {
        "type": "status_note",
        "code": code,
        "message": space_mixed_text(message),
        "scope": scope,
        "candidates": candidates or [],
        "citation_ids": citations or [],
    }


def missing_look_message(
    v: Views,
    query: str,
    person_id: str | None,
    group_id: str | None,
    event: dict | None,
    scope_word: str | None,
    *,
    date_requested: bool,
    event_requested: bool,
) -> str:
    if event:
        timing = "（所查日期）" if date_requested else ""
        return f"当前库内暂无{event['name']}{timing}可核实的服装品牌来源。"
    text = re.sub(r"^(?:昨天|前天|今天|最近|上周)\s*", "", query)
    match = UNKNOWN_SUBJECT.match(text)
    supplied_name = (
        match[1]
        if match and not re.search(r"^在|谁|艺人|明星|偶像", match[1])
        else None
    )
    subject = v.s.ref(person_id or group_id)
    name = subject["label"] if subject else supplied_name or "这位艺人"
    if date_requested and scope_word in {"演唱会", "巡演", "见面会", "音乐节"}:
        return f"库里还没收录{name}这一场的造型记录。"
    if scope_word:
        return f"库里还没收录{name}这次{scope_word}造型。"
    if event_requested:
        return f"库里还没收录{name}这一场的造型记录。"
    if date_requested:
        return f"库里还没收录{name}在所查日期的造型。"
    return f"库里暂无{name}符合描述的造型记录。"


def followups(
    notes: list[dict],
    event: dict | None,
    exact: list[dict],
    related: list[dict],
    topic: dict | None,
    brand: dict | None,
    *,
    scene: str | None,
    formal: bool,
    gender: str | None,
    budget: int | None,
    target: dict,
) -> list[dict]:
    if notes and notes[0]["candidates"]:
        return [
            {"label": ref["label"], "query": f"{ref['label']}怎么穿"}
            for ref in notes[0]["candidates"][:3]
        ]
    audience = {"men": "男士", "women": "女士"}.get(gender, "")
    if budget is not None and target["category"]:
        label = requested_item_label(target["category"], target["subcategory"])
        amount = min(budget * 2, 100_000)
        suggestions = (
            [
                {
                    "label": f"预算放到 {amount} 看看",
                    "query": f"预算 {amount} 元内买{audience}{label}",
                }
            ]
            if amount > budget
            else []
        )
        question = (
            f"{label}里面怎么搭"
            if target["category"] in {"outer", "onepiece"}
            else f"{label}怎么搭"
        )
        return [*suggestions, {"label": question, "query": f"{audience}{question}"}]
    if scene:
        name = "宴会" if formal else SCENES[scene][0]
        other = "约会" if scene == "commute" else "通勤"
        amount = min(budget * 2, 100_000) if budget else 1500 if formal else 1000
        suggestions = (
            [
                {
                    "label": f"预算 {amount} 内的{name}品牌",
                    "query": f"预算 {amount} 元以内的{audience}{name}品牌",
                }
            ]
            if budget != amount
            else []
        )
        return [
            *suggestions,
            {"label": f"换成{other}穿法", "query": f"{audience}{other}穿什么"},
        ]
    if exact or related:
        look = (exact or related)[0]
        person = look["person_label"]
        anchor = look["event_label"] or look["title"]
        return [
            {
                "label": "按预算找平替",
                "query": f"继续找{person}在{anchor}的穿搭，300 元以内的平替",
            },
            {"label": "换成通勤穿法", "query": f"这套{anchor}怎么改成通勤穿搭"},
        ]
    if event:
        return [{"label": "看这场的造型", "query": f"{event['name']}有哪些造型"}]
    if topic:
        return [{"label": "换成通勤穿法", "query": f"{topic['name']}怎么穿去通勤"}]
    if brand:
        return [
            {"label": "找更低价位的品牌", "query": f"{brand['name']}有哪些低价位平替"}
        ]
    return [
        {"label": "找日常穿法", "query": "通勤穿什么"},
        {"label": "看演出怎么穿", "query": "演唱会穿什么"},
    ]


def build_answer(
    db: Session,
    v: Views,
    request: AskRequest,
    prior: dict,
    *,
    observations: list[dict] | None = None,
    rewritten: list[str] | None = None,
    scene_rewrite: SceneRewrite | None = None,
) -> AnswerDraft:
    query = request.query
    follow = (
        bool(FOLLOWUP.search(query))
        or bool(BUDGET.fullmatch(query))
        or bool(prior and len(query) <= 24 and query.rstrip("？?").endswith("呢"))
    )
    r = resolve(v, query, prior if follow else None)
    for key in rewritten or []:
        if key in v.s.records and key.startswith(
            ("brand:", "person:", "group:", "event:", "topic:")
        ):
            prefix = key.split(":")[0]
            if not r.kind(prefix):
                r.matches.setdefault(key, "contextual")
                r.competing = [
                    candidate
                    for candidate in r.competing
                    if not candidate.startswith(prefix + ":")
                ]
    scope_word = look_scope(query)
    location = query_location(v, query, scope_word)
    event_id, event_options, conflicting_events = scoped_events(
        v, r, query, scope_word, location
    )
    named_event = bool(
        r.kind("event") or (not scope_word and NAMED_EVENT_HINT.search(query))
    )
    explicit_event = bool(named_event or scope_word)
    person_id = next(iter(r.kind("person")), None)
    group_id = next(iter(r.kind("group")), None)
    topic_id = next(iter(r.kind("topic")), None)
    brand_id = next(iter(r.kind("brand")), None)
    if topic_id and (
        person_id
        or group_id
        or event_id
        or (scope_word and re.search(r"穿了|穿着|穿的|是什么牌子|昨天|前天", query))
    ):
        r.matches.pop(topic_id)
        topic_id = None
    focus = next(iter(r.kind("look")), None)
    same_topic = (
        (not person_id or person_id == prior.get("person_id"))
        and not topic_id
        and (not group_id or group_id == prior.get("group_id"))
        and (not brand_id or brand_id == prior.get("brand_id"))
    )
    continuing = follow and same_topic
    if continuing:
        if RESELECT.search(query) and not event_id:
            focus = next(
                (key for key in prior.get("related", []) if key in v.looks), None
            )
        if (
            not focus
            and not explicit_event
            and not DATE_HINT.search(query)
            and "最近" not in query
        ):
            focus = prior.get("focused_look_id")
        if not explicit_event and not event_id:
            event_id = prior.get("event_id")
        person_id = person_id or prior.get("person_id")
        group_id = group_id or prior.get("group_id")
        brand_id = brand_id or prior.get("brand_id")
    if focus in v.looks:
        focused = v.looks[focus]
        if not explicit_event or not event_id or focused["event_id"] == event_id:
            person_id, event_id = focused["person_id"], focused["event_id"]
        else:
            focus = None
    else:
        focus = None

    for key in (person_id, group_id, brand_id, event_id):
        if key in v.s.records:
            r.matches.setdefault(key, "thread" if continuing else "contextual")
    event_id = event_id if event_id in v.s.records else None
    person_id = person_id if person_id in v.s.records else None
    group_id = group_id if group_id in v.s.records else None
    brand_id = brand_id if brand_id in v.s.records else None
    event = v.event(event_id) if event_id else None
    timezone = (
        v.s.records[event_id]["timezone"]
        if event_id and v.s.fact(event_id, "/timing")
        else None
    )
    today = v.s.now.astimezone(ZoneInfo(timezone or "Asia/Shanghai")).date()
    years = {int(event["date_start"][:4])} if event and event["date_start"] else set()
    date_from, date_to = explicit_dates(query, today, years)
    if (
        continuing
        and not DATE_HINT.search(query)
        and not focus
        and event_id == prior.get("event_id")
    ):
        date_from, date_to = prior.get("date_from"), prior.get("date_to")
    scene_intent = query_scene(query)
    formal = scene_intent == "party" and bool(FORMAL_OCCASION.search(query))
    destination = bool(
        not (
            r.matches
            or r.ambiguities
            or observations
            or explicit_event
            or DATE_HINT.search(query)
        )
        and not is_scene_request(query, scene_intent)
        and DESTINATION_QUESTION.search(normalize(query).replace(" ", ""))
    )
    if not destination:
        scene_rewrite = None
    pure_scene = not (r.matches or observations) and (
        scene_rewrite is not None or is_scene_request(query, scene_intent)
    )
    unknown_event = conflicting_events or bool(
        named_event and not (event_id or event_options)
    )
    if event:
        if event["event_type"] == "tour":
            stop = CITY_STOP.search(query)
            if stop and not includes(normalize(event["name"]), normalize(stop.group())):
                unknown_event = True
        elif location and not matches_location(event, location, scope_word):
            unknown_event = True
    ambiguous = event_options or list(r.competing)
    if len(r.kind("person")) > 1:
        ambiguous.extend(r.kind("person"))
    if (event_id or conflicting_events) and not event_options:
        ambiguous = [key for key in ambiguous if not key.startswith("event:")]
    candidates = [ref for key in dict.fromkeys(ambiguous) if (ref := v.s.ref(key))]
    if len(candidates) < 2 or pure_scene:
        candidates = []
    unresolved_day = bool(DATE_HINT.search(query)) and not date_from
    scope = {
        "person_id": person_id,
        "event_id": event_id,
        "date_from": date_from
        or (event["date_start"] if event and not unresolved_day else None),
        "date_to": date_to
        or (event["date_end"] if event and not unresolved_day else None),
    }
    profile = use_profile(request, prior, continuing)
    if scene_rewrite:
        profile["scene"] = scene_rewrite.scene
    scene = profile["scene"] or (
        LOOK_SCOPES[scope_word][0] if scope_word else "commute"
    )
    budget = profile["budget_cny"]
    terms = search_phrases(query, r.matched_terms)
    target = appearance(query)
    asked_category = target["category"]
    style = query_style(query)
    gender = (
        "men"
        if re.search(r"男生|男士|男朋友", query)
        else "women"
        if re.search(r"女生|女士|女朋友", query)
        else None
    )
    generic = not (
        r.matches
        or candidates
        or observations
        or unresolved_day
        or (explicit_event and not pure_scene)
    )
    budget_intent = generic and budget is not None and asked_category is not None
    style_intent = style if generic and not budget_intent else None
    asks_for_brands = bool(BRAND_LIST_QUESTION.search(query))
    scene_brand_intent = bool(
        generic
        and scene_intent
        and (asks_for_brands or re.search(r"(?:品牌|牌子)[？?]?$", query))
    )
    if (
        continuing
        and not (explicit_event or DATE_HINT.search(query))
        and not any(target.values())
    ):
        target = prior.get("target") or target
    described = any(target.values())
    target_item = (
        {**target, "subcategory": target["subcategory"] or "other", "details": []}
        if target["category"]
        else None
    )
    target_styles = (
        ["quiet_luxury", "minimal", "old_money"]
        if target["subcategory"] == "coat_long"
        else ["stage_party", "balletcore"]
        if "圣诞" in target["terms"]
        else []
    )
    exact = []
    matching_items: dict[str, list[dict]] = {}
    brand_intent = bool(
        brand_id
        and not (person_id or group_id or event_id or focus)
        and not explicit_event
    )
    looks_allowed = not (
        candidates
        or unknown_event
        or unresolved_day
        or pure_scene
        or budget_intent
        or style_intent
        or brand_intent
        or topic_id
        or (observations and not person_id and not group_id and not event_id)
    )
    if looks_allowed and (person_id or group_id or event_id or focus):
        event_ids = {event_id} if event_id else set()
        if event and event["event_type"] == "tour":
            event_ids.update(
                key
                for key in v.s.of("event")
                if v.s.records[key]["parent_event_id"] == event_id
                and v.s.fact(key, "/parent_event_id")
            )
        group_subjects = (
            {
                key
                for key in v.s.of("person")
                if v.s.records[key]["group_id"] == group_id
                and v.s.fact(key, "/group_id")
            }
            if group_id and not person_id
            else set()
        )
        options = [
            look
            for look in v.looks.values()
            if (not person_id or look["person_id"] == person_id)
            and (not group_id or person_id or look["person_id"] in group_subjects)
            and (not event_ids or look["event_id"] in event_ids)
            and (not focus or look["id"] == focus)
            and matches_look_scope(v, look, scope_word, location)
            and (
                not date_from
                or bool(look["date"] and date_from <= look["date"] <= date_to)
            )
            and (
                not brand_id or any(brand["id"] == brand_id for brand in look["brands"])
            )
            and (event_id or GRADES[look["verification"]] >= 2)
        ]
        if described:
            matching_items, scores = appearance_matches(v, options, target)
            options = [look for look in options if look["id"] in scores]
        if "最近" in query:
            exact = recent_looks(v, options)[:3]
        else:
            ranked = rank_looks(
                db, v, options, terms, 90 if event_id or date_from else 30
            )
            if described:
                ranked.sort(key=lambda look: scores[look["id"]], reverse=True)
            exact = ranked[:3]
    related = []
    if (
        looks_allowed
        and described
        and not (r.matches or explicit_event or DATE_HINT.search(query))
    ):
        options = [
            look for look in v.looks.values() if GRADES[look["verification"]] >= 2
        ]
        matching_items, _ = appearance_matches(v, options, target)
        related = rank_looks(
            db, v, [v.looks[key] for key in matching_items], terms, 30
        )[:1]
    if (
        person_id
        and not (exact or candidates)
        and (event_id or date_from or explicit_event or described)
    ):
        related = related_looks(
            db,
            v,
            person_id,
            event_id,
            exact,
            terms,
            single_day=bool(date_from and date_from == date_to),
        )
    if (
        not exact
        and person_id
        and not candidates
        and (date_from or location or unknown_event)
        and not (event and not unknown_event and not location)
    ):
        related = recent_looks(
            v,
            [
                look
                for look in v.looks.values()
                if look["person_id"] == person_id and GRADES[look["verification"]] >= 2
            ],
        )[:2]
    if described:
        related = related[:1]
    if brand_intent:
        related = recent_looks(
            v,
            [
                look
                for look in v.looks.values()
                if GRADES[look["verification"]] >= 2
                and any(brand["id"] == brand_id for brand in look["brands"])
            ],
        )[:1]
    if style_intent or pure_scene:
        related = recent_looks(
            v,
            [
                look
                for look in v.looks.values()
                if GRADES[look["verification"]] >= 2
                and (
                    style_intent in look["style_tags"]
                    if style_intent
                    else look["scene"] == scene
                    or (scene == "concert" and look["scene"] == "stage")
                )
            ],
        )
        if formal:
            related.sort(
                key=lambda look: (
                    any(
                        item["category"] == "onepiece"
                        for item in v.look_items[look["id"]]
                    ),
                    len(FORMAL_STYLE_WEIGHTS.keys() & set(look["style_tags"])),
                ),
                reverse=True,
            )
        related = related[: 2 if style_intent or scene == "concert" else 3]
    target_images = [
        row
        for row in (observations or [])
        if not row["needs_confirmation"] and row["category"]
    ]
    image_related = bool(
        target_images and not (person_id or group_id or explicit_event or date_from)
    )
    if image_related:
        related = image_look_matches(v, target_images)
    notes = []
    entity_rows = entries(v, r, event_id)
    event_refs = citation_ids(event)
    if candidates:
        notes.append(
            status_note(
                "ambiguous",
                "请确认你问的是哪一条资料。",
                scope,
                candidates,
                citation_ids(entity_rows),
            )
        )
    elif (
        not exact
        and not (pure_scene or brand_intent or topic_id)
        and (person_id or group_id or event_id or explicit_event or unresolved_day)
    ):
        message = missing_look_message(
            v,
            query,
            person_id,
            group_id,
            None if unknown_event else event,
            scope_word,
            date_requested=bool(DATE_HINT.search(query) or date_from),
            event_requested=named_event,
        )
        if unresolved_day:
            message += "补上完整日期可以再核对。"
        if related:
            message += (
                "以下是同一活动中其他日期或日期待核对的造型。"
                if event_id and all(look["event_id"] == event_id for look in related)
                else "以下是同人物近期有来源的造型。"
            )
        notes.append(
            status_note("no_exact_evidence", message, scope, citations=event_refs)
        )
    elif exact and any(not look["brands"] for look in exact):
        notes.append(
            status_note(
                "partial_evidence",
                "库内有造型记录，部分单品的品牌暂无可靠证据。",
                scope,
                citations=citation_ids(exact),
            )
        )
    if image_related and related:
        notes.append(
            status_note(
                "partial_evidence",
                "按已确认的单品特征找到库内相似造型，图片本身暂无可核对的同款记录。",
                scope,
                citations=citation_ids(related),
            )
        )
    if observations and len(target_images) != len(observations):
        notes.append(
            status_note(
                "image_confirmation",
                "请先确认图中单品的品类、颜色或面料，再按特征查找。",
                scope,
            )
        )
    unrecognized = not (
        r.matches or r.ambiguities or scene_intent or style or described or budget
    )
    if not (
        notes
        or exact
        or related
        or pure_scene
        or scene_brand_intent
        or style_intent
        or budget_intent
        or topic_id
        or brand_intent
        or target_images
    ):
        notes.append(
            status_note(
                "no_results",
                NO_RECOGNIZED_QUERY
                if unrecognized
                else "暂无可靠记录，可以先按场合和单品特征选款。",
                scope,
            )
        )
    brand = v.brand(brand_id) if brand_intent else None
    topic = v.topic(topic_id, include_brand_citations=False) if topic_id else None
    brand_selection = None
    if budget_intent:
        brand_selection = recommend_brands(
            v,
            budget=budget,
            category=asked_category,
            subcategory=target["subcategory"],
            gender=gender,
        )
    elif style_intent or pure_scene or scene_brand_intent:
        brand_selection = recommend_brands(
            v,
            style=style_intent,
            scene=scene if pure_scene or scene_brand_intent else None,
            budget=budget if scene_brand_intent else None,
            gender=gender,
            formal=formal,
        )
    elif topic and style and re.search(r"品牌|牌子", query):
        brand_selection = recommend_brands(
            v,
            style=style,
            gender=gender,
            preferred=[row["id"] for row in topic["related_brands"]],
        )
    brand_profile = None
    if brand:
        peers = neighbors(v, brand_id, budget_cny=budget)
        substitutes = neighbors(v, brand_id, budget=True, budget_cny=budget)
        brand_profile = {
            "type": "brand_profile",
            "brand": brand,
            "blurb": v.s.records[brand_id]["blurb"],
            "peers": peers,
            "dupe_brands": substitutes,
            "citation_ids": citation_ids([brand, peers, substitutes]),
        }
    active = (exact or related or [None])[0]
    wear = None
    catalog_items: list[Item] = []
    season = scene_rewrite.season if scene_rewrite else None
    if explicit_season := re.search(SEASON_WORD, query):
        season = SEASON_KEYS[explicit_season[0][0]]
    month = (
        SEASON_MONTH[season]
        if season
        else v.s.now.astimezone(ZoneInfo("Asia/Shanghai")).month
    )
    if topic:
        wear = topic_wear(scene, topic, v.s.records[topic_id])
    elif pure_scene or style_intent:
        wear, catalog_items = scene_wear(
            scene,
            month,
            profile["style_weights"],
            style=style_intent,
            menswear=gender == "men",
            formal=formal,
        )
    elif not (brand or candidates):
        if (
            generic
            and target["category"] in {"outer", "onepiece"}
            and INNER_LAYER_REQUEST.search(query)
        ):
            wear = item_wear(scene, target)
        elif active and (not described or active["id"] in matching_items):
            items = matching_items.get(active["id"], v.look_items[active["id"]])
            wear = wear_it(scene, look=active, items=items)
        elif target_item:
            wear = item_wear(scene, target_item)
    looks = [breakdown(v, look, "exact") for look in exact] + [
        breakdown(v, look, "related") for look in related
    ]
    topic_matches = (
        related_topics(
            v,
            r.matches,
            exact + related,
            {row["category"] for row in [target, *target_images] if row["category"]},
            topic_id,
            style=style_intent or (style if budget_intent else None),
            formal=formal,
        )
        if not budget_intent or style
        else []
    )
    blocks = (
        [{"type": "entity_card", "entities": entity_rows}] if entity_rows else []
    ) + notes
    summary, summary_claims = rules_summary(
        v,
        notes,
        looks,
        brand_profile,
        topic,
        wear if pure_scene or style_intent else None,
        brands=brand_selection,
        style=style_intent,
        budget=budget if budget_intent else None,
        scene_guidance=(
            scene_summary(scene, month, formal=formal)
            if (pure_scene or scene_brand_intent) and not style_intent
            else None
        ),
        target=target,
        preferred_items=matching_items if related and not r.matches else {},
    )
    if summary:
        blocks.append(summary)
    dupe_position = len(blocks)
    brand_list_first = bool(asks_for_brands and brand_selection and looks)
    if brand_list_first:
        blocks.append(brand_selection)
    blocks.extend(looks)
    if brand_profile:
        blocks.append(brand_profile)
    if topic:
        data = v.s.records[topic_id]
        blocks.append(
            {
                "type": "topic",
                "topic": topic,
                "how_to": data["how_to"],
                "key_items": data["key_items"],
            }
        )
    if brand_selection and not brand_list_first:
        blocks.append(brand_selection)
    dupe_blocks = []
    for row in target_images[:2]:
        image_item = {
            **{field: row.get(field) for field in TARGET_FIELDS},
            "subcategory": row["subcategory"] or "other",
            "color": row["colors"][0]["name"] if row["colors"] else None,
            "details": row["details"],
        }
        dupe_blocks.append(dupe(v, image_item, budget, None))
    if not (
        image_related
        or brand
        or topic
        or pure_scene
        or style_intent
        or brand_selection
        or candidates
    ):
        for look in exact or related:
            if len(dupe_blocks) >= 2:
                break
            items = (
                matching_items.get(look["id"], [])
                if described
                else v.look_items[look["id"]]
            )
            if items:
                item = items[0] if described else anchor_item(items)
                dupe_blocks.append(dupe(v, item, budget, look))
        if not dupe_blocks and target_item:
            dupe_blocks.append(
                dupe(v, target_item, budget, None, style_tags=target_styles)
            )
    if not brand_selection and (
        budget is not None
        or re.search(r"平替|替代", query)
        or ("预算" in query and not NO_BUDGET.search(query))
    ):
        blocks[dupe_position:dupe_position] = dupe_blocks
    else:
        blocks.extend(dupe_blocks)
    if wear:
        blocks.append(wear)
    if topic_matches:
        blocks.append(
            {
                "type": "trend_context",
                "cards": topic_matches,
                "citation_ids": citation_ids(topic_matches),
            }
        )
    blocks.append(
        {
            "type": "follow_ups",
            "suggestions": hot_queries()[:3]
            if notes and notes[0]["message"] == NO_RECOGNIZED_QUERY
            else [
                {key: space_mixed_text(value) for key, value in suggestion.items()}
                for suggestion in followups(
                    notes,
                    event,
                    exact,
                    related,
                    topic,
                    brand,
                    scene=scene if pure_scene or scene_brand_intent else None,
                    formal=formal,
                    gender=gender,
                    budget=budget if budget_intent or scene_brand_intent else None,
                    target=target,
                )
            ],
        }
    )
    codes = {note["code"] for note in notes}
    sparse = (pure_scene or style_intent or budget_intent) and len(looks) < 2
    meaningful = not unrecognized or destination or bool(STYLING_REQUEST.search(query))
    recommendation = None
    if (
        meaningful and codes & MISSING_EVIDENCE or sparse or scene_rewrite
    ) and not codes & {"ambiguous", "image_confirmation"}:
        rec_scene = (
            scene
            if (profile["scene"] or scope_word)
            else EVENT_RECOMMENDATION_SCENE.get(event["event_type"])
            if event
            else None
        )
        recommendation = RecommendationIntent(
            basis="partial_source" if looks else "no_source",
            scene=rec_scene,
            style=style,
            person_id=person_id,
            budget=budget,
            gender=gender,
            target=target,
            style_weights=profile["style_weights"],
            month=month,
            destination=destination,
            formal=formal,
        )
        if fallback := rules_recommendation(
            v,
            recommendation,
            catalog_items,
            brand_selection,
            used_scene_wear=bool(pure_scene or style_intent),
        ):
            insert_recommendation(blocks, fallback)
    blocks.append({"type": "citations", "items": v.s.resolve(citation_ids(blocks))})
    memory = {
        **profile,
        "person_id": person_id,
        "group_id": group_id,
        "event_id": event_id,
        "brand_id": brand_id,
        "target": target if described else None,
        "date_from": date_from,
        "date_to": date_to,
        "focused_look_id": focus or (exact[0]["id"] if exact else None),
        "related": [row["id"] for row in related],
    }
    return AnswerDraft(blocks, memory, summary_claims, recommendation)
