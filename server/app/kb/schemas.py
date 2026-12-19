import json
import re
from datetime import UTC, datetime
from datetime import date as Date
from typing import Annotated, Literal, Self
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    TypeAdapter,
    field_validator,
    model_validator,
)

from app.kb.taxonomy import (
    GRADES,
    Category,
    EvidenceGrade,
    SceneKey,
    StyleAxis,
    valid_shape,
)

SourceKind = Literal[
    "purchased", "licensed", "manual", "editorial", "user"
]
License = Literal[
    "citation_only", "licensed_data", "licensed_media", "owned", "permission_pending"
]
Short = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]
Key = Annotated[
    str, StringConstraints(max_length=64, pattern=r"^[a-z0-9]+(?:[-_][a-z0-9]+)*$")
]
LocalID = Annotated[
    Key, StringConstraints(max_length=24, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
]
Country = Annotated[str, StringConstraints(pattern=r"^[A-Z]{2}$")]
Hex = Annotated[str, StringConstraints(pattern=r"^#[0-9A-Fa-f]{6}$")]
Weight = Annotated[float, Field(ge=0, le=1)]
Amount = Annotated[int, Field(ge=0, le=2**63 - 1)]
StyleVec = Annotated[dict[StyleAxis, Weight], Field(max_length=24)]
Availability = Literal[
    "unknown", "preorder", "in_stock", "sold_out", "archived", "custom_only"
]
Silhouette = Literal[
    "oversized", "relaxed", "straight", "fitted", "a_line", "wide", "cropped"
]
Fit = Literal[
    "petite_friendly", "oversized", "slim_small", "tall_euro", "curvy_friendly"
]
Appearance = ("category", "subcategory", "color", "material", "silhouette", "details")
ID_PATTERN = re.compile(
    r"^(brand|person|group|event|look|source|topic):[a-z0-9]+(?:-[a-z0-9]+)*$"
)


def check_id(value: str) -> str:
    if len(value) > 128 or not ID_PATTERN.fullmatch(value):
        raise ValueError("invalid entity ID")
    return value


def id_for(*kinds: str) -> AfterValidator:
    def validate(value: str) -> str:
        check_id(value)
        if value.split(":")[0] not in kinds:
            raise ValueError("wrong ID prefix")
        return value

    return AfterValidator(validate)


SourceID = Annotated[str, id_for("source")]
BrandID = Annotated[str, id_for("brand")]
PeopleID = Annotated[str, id_for("person", "group")]
GroupID = Annotated[str, id_for("group")]
PersonID = Annotated[str, id_for("person")]
EventID = Annotated[str, id_for("event")]


def public_url(value: str) -> str:
    try:
        parsed = urlsplit(value)
        host = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise ValueError("invalid HTTPS URL") from exc
    if (
        parsed.scheme != "https"
        or not host
        or "." not in host
        or parsed.username
        or parsed.password
        or re.search(r"[\s\\]", value)
    ):
        raise ValueError("expected a public HTTPS URL")
    netloc = f"{host}:{port}" if port and port != 443 else host
    query = [
        (key, val)
        for key, val in parse_qsl(parsed.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in {"gclid", "fbclid"}
    ]
    return urlunsplit(("https", netloc, parsed.path or "/", urlencode(query), ""))


URL = Annotated[str, StringConstraints(max_length=2048), AfterValidator(public_url)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


def calendar_day(value: object) -> Date:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("expected YYYY-MM-DD date")
    return Date.fromisoformat(value)


CalendarDay = Annotated[Date, BeforeValidator(calendar_day)]


class SourceData(StrictModel):
    kind: SourceKind
    platform: Short
    title: Text
    url: URL
    captured_at: AwareDatetime
    license: License
    terms_note: Text
    author_handle: Short | None = None
    published_at: AwareDatetime | None = None
    content_sha256: (
        Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")] | None
    ) = None
    origin_key: Key | None = None
    allow_external_processing: bool = False

    @model_validator(mode="after")
    def defaults(self) -> Self:
        if "allow_external_processing" not in self.model_fields_set:
            self.allow_external_processing = (
                self.kind in {"manual", "editorial"} and self.license == "citation_only"
            )
        if self.published_at and self.published_at > self.captured_at:
            raise ValueError("published_at is after captured_at")
        return self

    @field_validator("captured_at", "published_at", mode="before")
    @classmethod
    def timestamp(cls, value: object) -> object:
        if value is not None and (
            not isinstance(value, str)
            or not re.fullmatch(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})",
                value,
            )
        ):
            raise ValueError("expected RFC 3339 timestamp")
        return datetime.fromisoformat(value) if value is not None else None

    @field_validator("captured_at", "published_at")
    @classmethod
    def utc(cls, value: datetime | None) -> datetime | None:
        return value.astimezone(UTC) if value else None


class Evidence(StrictModel):
    path: Annotated[str, StringConstraints(min_length=2, max_length=240)]
    source_id: SourceID
    grade: EvidenceGrade
    locator: Text | None = None


class Alias(StrictModel):
    value: Short
    lang: Literal["zh", "en", "ko", "ja", "und"]
    kind: Literal[
        "translation", "romanization", "nickname", "abbrev", "typo", "context"
    ]
    requires_context: bool = False

    @model_validator(mode="after")
    def context(self) -> Self:
        if self.kind in {"typo", "context"}:
            self.requires_context = True
        return self


class EntityData(StrictModel):
    evidence: Annotated[list[Evidence], Field(min_length=1, max_length=300)]


class NamedData(EntityData):
    name: Short
    aliases: Annotated[list[Alias], Field(max_length=32)]


class PriceBand(StrictModel):
    min_minor: Amount
    max_minor: Amount

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.min_minor > self.max_minor:
            raise ValueError("price band min_minor exceeds max_minor")
        return self


class ItemShape(StrictModel):
    category: Category
    subcategory: Key

    @model_validator(mode="after")
    def shape(self) -> Self:
        if not valid_shape(self.category, self.subcategory):
            raise ValueError("subcategory does not belong to category")
        return self


class KeyItem(ItemShape):
    key: Key
    label: Short


class Channel(StrictModel):
    key: Key
    label: Short
    kind: Literal[
        "brand_site", "official_store", "authorized_retailer", "marketplace_search"
    ]
    url: URL | None = None


class BrandData(NamedData):
    name_zh: Short | None = None
    country: Country | None = None
    tier: Annotated[int, Field(ge=1, le=5)] | None = None
    price_band_cny: PriceBand | None = None
    style_vec: StyleVec
    scene_tags: Annotated[list[SceneKey], Field(max_length=15)]
    categories: Annotated[list[Category], Field(max_length=7)]
    signature_items: Annotated[list[KeyItem], Field(max_length=32)]
    palette: Annotated[list[Hex], Field(max_length=8)]
    channels_cn: Annotated[list[Channel], Field(max_length=24)]
    peers: Annotated[list[BrandID], Field(max_length=32)]
    dupe_brands: Annotated[list[BrandID], Field(max_length=32)]
    blurb: Text | None = None
    gender_focus: Literal["women", "men", "unisex"] | None = None
    fit_profile: Annotated[list[Fit], Field(max_length=5)] = Field(default_factory=list)
    buy_difficulty_cn: Literal["easy_cn", "buyer_shop", "cross_border"] | None = None
    search_keywords_cn: Annotated[list[Short], Field(max_length=8)] = Field(
        default_factory=list
    )
    status: Literal["active", "paused", "rebranded"] | None = None


class BrandLink(StrictModel):
    brand_id: BrandID
    relation: Literal["ambassador", "frequent"]


class PersonData(NamedData):
    entity_kind: Literal["person", "group"]
    name_zh: Short | None = None
    group_id: GroupID | None = None
    role: (
        Literal["singer", "performer", "actor", "model", "designer", "creator", "other"]
        | None
    ) = None
    style_vec: StyleVec
    brand_links: Annotated[list[BrandLink], Field(max_length=40)]


class EventData(NamedData):
    event_type: Literal[
        "tour",
        "tour_stop",
        "fan_meeting",
        "airport",
        "awards",
        "brand_event",
        "runway",
        "music_video",
        "other",
    ]
    date_start: CalendarDay | None = None
    date_end: CalendarDay | None = None
    timezone: Short | None = None
    city: Short | None = None
    country: Country | None = None
    venue: Short | None = None
    parent_event_id: EventID | None = None
    people: Annotated[list[PeopleID], Field(max_length=100)]
    attendance_estimate: Amount | None = None

    @model_validator(mode="after")
    def dates(self) -> Self:
        if self.timezone:
            try:
                ZoneInfo(self.timezone)
            except (ValueError, ZoneInfoNotFoundError) as exc:
                raise ValueError("unknown IANA timezone") from exc
        if self.date_start or self.date_end:
            if not self.date_start or not self.date_end or not self.timezone:
                raise ValueError("dates require both endpoints and timezone")
            if self.date_start > self.date_end:
                raise ValueError("date_start is after date_end")
        if self.event_type == "tour_stop" and not self.parent_event_id:
            raise ValueError("tour_stop requires a parent event")
        return self


class PriceObservation(StrictModel):
    amount_minor: Amount
    currency: Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]
    market_country: Country
    kind: Literal["listed", "reported_equivalent"]
    approximate: bool
    observed_on: CalendarDay

    @model_validator(mode="after")
    def equivalent(self) -> Self:
        if self.kind == "reported_equivalent" and not self.approximate:
            raise ValueError("reported_equivalent must be approximate")
        return self


class LookItem(ItemShape):
    local_id: LocalID
    color: Annotated[Short, StringConstraints(max_length=60)] | None = None
    material: Annotated[Short, StringConstraints(max_length=60)] | None = None
    silhouette: Silhouette | None = None
    details: Annotated[list[Short], Field(max_length=8)]
    brand_id: BrandID | None = None
    product_name: Short | None = None
    price: PriceObservation | None = None
    availability: Availability
    availability_observed_on: CalendarDay | None = None
    offer_relation: Literal["same_release", "official_reissue"] | None = None
    offer_url: URL | None = None
    confidence: Weight | None = None

    @model_validator(mode="after")
    def offer(self) -> Self:
        if self.availability == "unknown":
            if self.availability_observed_on or self.offer_relation or self.offer_url:
                raise ValueError("unknown availability cannot carry offer information")
        elif self.availability_observed_on is None:
            raise ValueError("availability needs an observation date")
        return self


class StylingNote(StrictModel):
    key: Key
    kind: Literal["hair", "accessory_observed", "styling"]
    text: Text


class Metric(StrictModel):
    key: Key
    kind: Literal["fancam_views"]
    scope: Literal["look", "outfit_at_event"]
    value: Amount
    approximate: bool
    observed_on: CalendarDay


class LookData(EntityData):
    person_id: PersonID
    event_id: EventID | None = None
    date: CalendarDay | None = None
    title: Short
    scene: SceneKey
    style_tags: Annotated[list[StyleAxis], Field(max_length=24)]
    verification: EvidenceGrade
    image_url: URL | None = None
    image_source_id: SourceID | None = None
    styling_notes: Annotated[list[StylingNote], Field(max_length=32)]
    metrics: Annotated[list[Metric], Field(max_length=32)]
    items: Annotated[list[LookItem], Field(min_length=1, max_length=12)]

    @model_validator(mode="after")
    def image_pair(self) -> Self:
        if bool(self.image_url) != bool(self.image_source_id):
            raise ValueError("image URL and source must appear together")
        return self


class TopicHowTo(StrictModel):
    key: Key
    text: Text


class TopicSignal(StrictModel):
    key: Key
    kind: Literal["platform_note_count", "media_mentions", "search_index"]
    platform: Short
    value: Amount
    approximate: bool
    observed_on: CalendarDay


class TopicData(EntityData):
    name: Short
    aliases: Annotated[list[Short | Alias], Field(max_length=32)]
    topic_kind: Literal["style", "item", "color", "material"]
    season: Annotated[str, StringConstraints(pattern=r"^\d{4}(SS|AW)$")] | None = None
    summary: Text
    style_tags: Annotated[list[StyleAxis], Field(max_length=24)]
    scene_tags: Annotated[list[SceneKey], Field(max_length=15)]
    key_items: Annotated[list[KeyItem], Field(max_length=32)]
    related_brands: Annotated[list[BrandID], Field(max_length=32)]
    how_to: Annotated[list[TopicHowTo], Field(max_length=24)]
    signals: Annotated[list[TopicSignal], Field(max_length=32)]


class Envelope(StrictModel):
    schema_version: Literal[1]
    id: Annotated[str, AfterValidator(check_id)]

    @field_validator("schema_version", mode="before")
    @classmethod
    def version_integer(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("schema_version must be an integer")
        return value


class SourceRecord(Envelope):
    type: Literal["sources"]
    id: SourceID
    data: SourceData


class BusinessRecord(Envelope):
    source_id: SourceID


class BrandRecord(BusinessRecord):
    type: Literal["brands"]
    id: BrandID
    data: BrandData


class PersonRecord(BusinessRecord):
    type: Literal["people"]
    id: PeopleID
    data: PersonData


class EventRecord(BusinessRecord):
    type: Literal["events"]
    id: EventID
    data: EventData


class LookRecord(BusinessRecord):
    type: Literal["looks"]
    id: Annotated[str, id_for("look")]
    data: LookData


class TopicRecord(BusinessRecord):
    type: Literal["topics"]
    id: Annotated[str, id_for("topic")]
    data: TopicData


Record = (
    SourceRecord | BrandRecord | PersonRecord | EventRecord | LookRecord | TopicRecord
)
RecordAdapter = TypeAdapter(Annotated[Record, Field(discriminator="type")])


def required_paths(record: BusinessRecord) -> dict[str, int]:
    data = record.data
    paths = {"/identity": 0}
    if isinstance(data, BrandData):
        paths.update(
            {f"/{key}": 0 for key in ("name_zh", "country") if getattr(data, key)}
        )
        paths.update({f"/categories/{key}": 0 for key in data.categories})
        paths.update({f"/channels_cn/{row.key}": 2 for row in data.channels_cn})
    elif isinstance(data, PersonData):
        paths.update(
            {
                f"/{key}": 0
                for key in ("name_zh", "group_id", "role")
                if getattr(data, key)
            }
        )
        paths.update(
            {
                f"/brand_links/{row.brand_id}/{row.relation}": 2
                for row in data.brand_links
            }
        )
    elif isinstance(data, EventData):
        if data.date_start or data.timezone:
            paths["/timing"] = 0
        if data.city or data.country or data.venue:
            paths["/location"] = 0
        paths.update({f"/people/{key}": 0 for key in data.people})
        if data.parent_event_id:
            paths["/parent_event_id"] = 0
        if data.attendance_estimate is not None:
            paths["/attendance_estimate"] = 0
    elif isinstance(data, LookData):
        if data.image_url:
            paths["/image"] = 0
        paths.update({f"/styling_notes/{row.key}": 0 for row in data.styling_notes})
        paths.update({f"/metrics/{row.key}": 0 for row in data.metrics})
        for item in data.items:
            prefix = f"/items/{item.local_id}"
            paths.update(
                {f"{prefix}/{field}": 0 for field in Appearance if getattr(item, field)}
            )
            paths.update(
                {
                    f"{prefix}/{field}": 0
                    for field in ("brand_id", "product_name", "price")
                    if getattr(item, field) is not None
                }
            )
            if item.availability != "unknown":
                paths[f"{prefix}/offer"] = 0
    elif isinstance(data, TopicData):
        paths.update({f"/signals/{row.key}": 2 for row in data.signals})
    return paths


def check_evidence(record: BusinessRecord) -> None:
    data = record.data
    paths = required_paths(record)
    accepted = set(paths)
    if isinstance(data, BrandData):
        accepted.update(
            f"/{key}" for key in ("tier", "price_band_cny") if getattr(data, key)
        )
        accepted.update(f"/signature_items/{row.key}" for row in data.signature_items)
    if isinstance(data, LookData):
        accepted.update(f"/items/{item.local_id}/appearance" for item in data.items)
    if not any(
        e.path == "/identity" and e.source_id == record.source_id for e in data.evidence
    ):
        raise ValueError("primary source must support /identity")
    seen = set()
    grades: dict[str, int] = {}
    for e in data.evidence:
        if e.path not in accepted or (e.path, e.source_id) in seen:
            raise ValueError(f"invalid or duplicate evidence path: {e.path}")
        seen.add((e.path, e.source_id))
        grades[e.path] = max(grades.get(e.path, -1), GRADES[e.grade])
    for path, minimum in paths.items():
        grade = grades.get(path, -1)
        if path.startswith("/items/") and path.split("/")[-1] in Appearance:
            grade = max(grade, grades.get(path.rsplit("/", 1)[0] + "/appearance", -1))
        if grade < minimum:
            raise ValueError(f"missing eligible evidence: {path}")
    if isinstance(data, LookData) and GRADES[data.verification] > grades["/identity"]:
        raise ValueError("verification exceeds identity evidence")
    if isinstance(data, PersonData) and (
        data.entity_kind != record.id.split(":")[0]
        or (data.entity_kind == "group" and data.group_id)
    ):
        raise ValueError("invalid person/group identity")
    for field in (
        "aliases",
        "categories",
        "scene_tags",
        "style_tags",
        "peers",
        "dupe_brands",
        "people",
        "brand_links",
        "channels_cn",
        "signature_items",
        "items",
        "styling_notes",
        "metrics",
        "key_items",
        "how_to",
        "signals",
        "related_brands",
        "fit_profile",
    ):
        values = getattr(data, field, [])
        keys = [
            getattr(value, "local_id", getattr(value, "key", None))
            if hasattr(value, "local_id") or hasattr(value, "key")
            else repr(value)
            for value in values
        ]
        if len(keys) != len(set(keys)):
            raise ValueError(f"duplicate entries in {field}")
    if isinstance(data, LookData) and any(
        len(f"item:{record.id[5:]}/{item.local_id}") > 128 for item in data.items
    ):
        raise ValueError("item ID exceeds 128 characters")


def unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def strict_json(raw: bytes | str) -> object:
    def bad_constant(_value: str) -> object:
        raise ValueError("non-finite number")

    return json.loads(raw, object_pairs_hook=unique_pairs, parse_constant=bad_constant)


def parse_record(raw: bytes) -> Record:
    raw = raw.decode("utf-8", errors="strict")
    strict_json(raw)
    record = RecordAdapter.validate_json(raw)
    if isinstance(record, BusinessRecord):
        check_evidence(record)
    return record
