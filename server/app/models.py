from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, StringConstraints, model_validator

StyleKey = Literal[
    "urban_minimal",
    "avant_romantic",
    "quiet_luxury",
    "retro",
    "street",
    "athleisure",
    "preppy",
    "utility",
]
Scene = Literal["commute", "date", "concert", "interview", "weekend", "travel", "party", "campus"]
Slot = Category = Literal["outer", "top", "bottom", "onepiece", "shoes"]
Shape = Literal[
    "coat_long",
    "trench",
    "blazer",
    "bomber",
    "leather_jacket",
    "puffer",
    "denim_jacket",
    "cardigan",
    "shacket",
    "tee",
    "shirt",
    "knit_sweater",
    "turtleneck",
    "camisole",
    "hoodie",
    "blouse",
    "polo",
    "wide_trousers",
    "straight_jeans",
    "slim_trousers",
    "pleated_skirt",
    "slip_skirt",
    "cargo_pants",
    "shorts",
    "mini_skirt",
    "slip_dress",
    "shirt_dress",
    "knit_dress",
    "loafers",
    "sneakers",
    "chunky_sneakers",
    "ankle_boots",
    "tall_boots",
    "pumps",
    "mary_janes",
    "derby",
]
Texture = Literal[
    "wool",
    "knit",
    "satin",
    "denim",
    "leather",
    "cotton",
    "linen",
    "nylon",
    "tweed",
    "corduroy",
    "sheer",
    "suede",
    "jersey",
]
Evidence = Literal["verified", "user_described", "image_inferred", "unknown"]
CheckStatus = Literal["compatible", "conditional_tension", "hard_conflict"]
Tier = Literal["safe", "personal", "breakthrough"]
ScoreKey = Literal[
    "style", "material", "silhouette", "preference", "occasion", "color", "exploration"
]
Attribute = Literal["composition", "weave", "sheen", "weight", "drape", "structure"]
Season = Literal["spring", "summer", "autumn", "winter"]
SourceType = Literal["runway", "street", "brand", "celebrity_style"]
Scope = Literal["today", "long_term", "explore"]
SavedType = Literal["favorite", "plan", "worn"]
InteractionType = Literal["favorite", "plan", "worn", "reject", "unfavorite"]
Engine = Literal["rules", "llm"]
Fraction = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]
StyleMix = dict[StyleKey, Fraction]
Hex = Annotated[str, StringConstraints(pattern=r"^#[0-9A-Fa-f]{6}$")]
InputText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class Evidenced[T](BaseModel):
    value: T | None
    evidence: Evidence


class Materials(BaseModel):
    composition: Evidenced[str]
    weave: Evidenced[str]
    sheen: Evidenced[Literal["matte", "soft", "high"]]
    weight: Evidenced[Literal["light", "mid", "heavy"]]
    drape: Evidenced[Literal["fluid", "medium", "stiff"]]
    structure: Evidenced[Literal["structured", "soft", "unstructured"]]


class ReferenceColor(BaseModel):
    name: str
    hex: Hex


class ItemColor(ReferenceColor):
    family: Literal["neutral", "warm", "cool", "earth", "bright", "dark"]


class Render(BaseModel):
    shape: Shape
    texture: Texture
    length: Literal["cropped", "regular", "long"] | None = Field(
        default=None, exclude_if=lambda v: v is None
    )


class Item(BaseModel):
    id: str
    name: str
    name_en: str
    category: Category
    color: ItemColor
    pattern: Literal["solid", "stripe", "check", "print"]
    silhouette: Literal["oversized", "relaxed", "straight", "fitted", "a_line", "wide", "cropped"]
    materials: Materials
    warmth: Literal[1, 2, 3, 4, 5]
    formality: Literal[1, 2, 3, 4, 5]
    styles: StyleMix
    occasions: list[Scene]
    seasons: list[Season]
    render: Render
    tags: list[str]


class LookItem(BaseModel):
    slot: Slot
    item: Item
    locked: bool
    role: Literal["core", "support"]


class Weather(BaseModel):
    city: str
    temp_c: Annotated[float, Field(allow_inf_nan=False)]
    condition: Literal["sunny", "cloudy", "rain", "wind", "snow"]
    label: str


class TargetStyle(BaseModel):
    key: StyleKey
    label: str
    mix: StyleMix


class MaterialRelation(BaseModel):
    a: str
    b: str
    kind: str
    text: str


class SwapSuggestion(BaseModel):
    slot: Slot
    from_id: str
    to: Item
    reason: str


class ReferenceAttribute(BaseModel):
    attribute: Attribute
    value: str | None
    evidence: Evidence


class MaterialEvidence(ReferenceAttribute):
    item_id: str


class LookDetails(BaseModel):
    silhouette: str
    layering: str
    occasions: list[Scene]
    material_evidence: list[MaterialEvidence]


class CheckNote(BaseModel):
    status: CheckStatus
    text: str
    item_ids: list[str]


class LookCheck(BaseModel):
    status: CheckStatus
    notes: list[CheckNote]


class Score(BaseModel):
    total: float
    breakdown: dict[ScoreKey, float]


class CharterVersion(BaseModel):
    series: StyleKey
    version: str


class LookContext(BaseModel):
    scene: Scene | None
    weather: Weather | None


class Look(BaseModel):
    id: str
    version: int
    parent_id: str | None
    tier: Tier
    title: str
    target_style: TargetStyle
    formula: str
    items: list[LookItem]
    core_item_id: str
    material_relations: Annotated[list[MaterialRelation], Field(min_length=2, max_length=2)]
    swap_suggestion: SwapSuggestion
    details: LookDetails
    check: LookCheck
    score: Score
    palette: Annotated[list[Hex], Field(min_length=3, max_length=5)]
    charter: CharterVersion
    context: LookContext


class Constraint(BaseModel):
    kind: Literal[
        "avoid_color", "avoid_material", "avoid_shape", "prefer_style", "prefer_color", "other"
    ]
    value: str


class Memory(BaseModel):
    id: str
    text: str
    scope: Scope
    constraint: Constraint
    expires_at: str | None
    created_at: str
    active: bool


class StyleCard(BaseModel):
    id: str
    name: str
    mix: StyleMix
    keywords: list[str]
    palette: list[Hex]
    loved_materials: list[str]
    avoid: list[str]
    signature_formula: str
    summary: str

    @model_validator(mode="after")
    def unit_mix(self) -> Self:
        if abs(sum(self.mix.values()) - 1) > 1e-6:
            raise ValueError("风格占比之和须为 1")
        return self


class DetectedItem(BaseModel):
    category: Category
    shape: Shape
    color: ReferenceColor
    attributes: list[ReferenceAttribute]


class ReferenceSource(BaseModel):
    type: Literal["upload", "preset"]
    reference_id: str | None


class ParsedReference(BaseModel):
    palette: list[Hex] = Field(min_length=5, max_length=5)
    style_mix: StyleMix
    detected_items: list[DetectedItem] = Field(min_length=2, max_length=4)
    questions: list[str] = Field(max_length=2)
    source: ReferenceSource


class Reference(BaseModel):
    id: str
    title: str
    source_type: SourceType
    caption: str
    image_url: str
    palette: list[Hex]
    style_mix: StyleMix


class Charter(BaseModel):
    series: StyleKey
    label: str
    version: str
    target_scenes: list[Scene]
    typical_combos: list[str]
    counter_examples: list[str]
    break_conditions: list[str]
    review_notes: list[str]


class GenerateSource(BaseModel):
    type: Literal["reference", "scene", "muse", "today"]
    reference_id: str | None = None
    parsed: ParsedReference | None = None
    scene: Scene | None = None


class GenerateRequest(BaseModel):
    source: GenerateSource
    style_mix: StyleMix = Field(default_factory=dict)
    weather: Weather | None = None
    locked_item_ids: list[str] = Field(default_factory=list, max_length=5)
    reject_item_ids: list[str] = Field(default_factory=list, max_length=250)
    seed: int = 0


class GenerationModel(BaseModel):
    engine: Engine
    version: str
    elapsed_ms: int


class Generated(BaseModel):
    task_id: str
    formulas: list[str]
    looks: list[Look]
    model: GenerationModel


class Alternative(BaseModel):
    item: Item
    predicted: CheckStatus
    reason: str


class SwapRequest(BaseModel):
    slot: Slot
    item_id: str


class LockRequest(BaseModel):
    item_id: str
    locked: bool


class ModifyRequest(BaseModel):
    instruction: InputText


class Change(BaseModel):
    slot: Slot
    constraints: list[str]


class Interpretation(BaseModel):
    keep: list[Slot]
    change: list[Change]
    memory: Memory | None
    engine: Engine


class Diff(BaseModel):
    slot: Slot
    from_id: str
    to_id: str


class Modified(BaseModel):
    interpretation: Interpretation
    look: Look
    diff: list[Diff]


class InteractionRequest(BaseModel):
    look_id: str
    type: InteractionType
    note: InputText | None = None


class InteractionResult(BaseModel):
    ok: Literal[True] = True
    saved_state: list[SavedType]


class MemoryRequest(BaseModel):
    text: InputText


class MemoryPatch(BaseModel):
    scope: Scope | None = None
    active: bool | None = None


class ReferenceRequest(BaseModel):
    reference_id: str


class MuseDeckCard(BaseModel):
    id: str
    title: str
    look: Look
    style_mix: StyleMix
    tags: list[str]


class MuseVote(BaseModel):
    card_id: str
    vote: Literal["like", "try", "dislike"]


class MuseRequest(BaseModel):
    votes: list[MuseVote] = Field(max_length=10)
    slider_mix: StyleMix | None = None


class Today(BaseModel):
    weather: Weather
    scene_hint: Scene
    look: Look
    reasons: list[str]
    memories_applied: list[Memory]


class Indicators(BaseModel):
    material: str
    weather: str
    color: str
    style: str
    scene: str


class Breakdown(BaseModel):
    id: str
    kind: Literal["runway", "celebrity_style", "brand"]
    title: str
    subject: str
    image_url: str
    palette: list[Hex]
    indicators: Indicators
    lessons: list[str]
    look: Look


class Series(BaseModel):
    key: StyleKey
    label: str
    charter_version: str
    week: str
    looks: list[Look]


class HotLook(BaseModel):
    look: Look
    rank: int
    saves: int
    remixes: int
    grounded_critiques: int


class Explore(BaseModel):
    series: list[Series]
    hot_72h: list[HotLook]
    breakdowns: list[Breakdown]


class ProgressThresholds(BaseModel):
    account_age_days: int = 14
    active_days_28: int = 8
    weeks_spanned: int = 2
    private_tasks: int = 3
    structured_critiques: int = 1


class Progress(BaseModel):
    account_age_days: int
    active_days_28: int
    weeks_spanned: int
    private_tasks: int
    structured_critiques: int
    safety_clear: bool
    thresholds: ProgressThresholds
    unlocked: bool
    next_steps: list[str]
