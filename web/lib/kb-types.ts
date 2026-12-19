// Copied from docs/SPEC.md v2.0 §4. Keep field names identical to the server.

export type StyleAxis =
  | "quiet_luxury" | "old_money" | "minimal" | "clean_fit" | "french_chic" | "korean_casual"
  | "preppy" | "office_siren" | "balletcore" | "sweet_cool" | "y2k" | "avant_garde"
  | "grunge_rock" | "streetwear" | "workwear" | "gorpcore" | "techwear" | "athleisure"
  | "new_chinese" | "retro_glam" | "dopamine" | "boho_chic" | "stage_party" | "classic_luxury";

export type KbScene =
  | "commute" | "date" | "concert" | "interview" | "weekend" | "travel" | "party" | "campus"
  | "airport" | "stage" | "runway" | "outdoor" | "sport" | "photo_shoot" | "other";

export type KbCategory = "outer" | "top" | "bottom" | "onepiece" | "shoes" | "bag" | "accessory";

export type EvidenceGrade = "verified" | "reported" | "community" | "unverified";
export type EntityKind = "person" | "group" | "event" | "brand" | "look" | "topic";
export type EntityRef = { id: string; kind: EntityKind; label: string };
export type FactRef = { grade: EvidenceGrade; citation_ids: string[] };

export type Citation = {
  id: string;
  source_id: string;
  title: string;
  platform: string;
  url: string;
  published_at: string | null;
  captured_at: string;
  grade: EvidenceGrade;
  locator: string | null;
  applies_to: { entity_id: string; path: string }[];
};

export type PriceObservation = {
  amount_minor: number;
  currency: string;
  market_country: string;
  kind: "listed" | "reported_equivalent";
  approximate: boolean;
  observed_on: string;
};

export type Swatch = { hex: string; label: string; weight: number };

export type LookCard = {
  id: string;
  title: string;
  person_id: string;
  person_label: string;
  event_id: string | null;
  event_label: string | null;
  date: string | null;
  scene: KbScene;
  style_tags: StyleAxis[];
  verification: EvidenceGrade;
  image_url: string | null;
  swatches: Swatch[];
  brands: EntityRef[];
  citation_ids: string[];
};

export type ItemField =
  | "category" | "subcategory" | "color" | "material" | "silhouette" | "details"
  | "brand" | "product_name" | "price" | "offer";

export type Availability = "unknown" | "preorder" | "in_stock" | "sold_out" | "archived" | "custom_only";

export type ItemView = {
  id: string;
  category: KbCategory;
  subcategory: string;
  color: string | null;
  color_hex: string | null;
  material: string | null;
  silhouette: string | null;
  details: string[];
  brand: EntityRef | null;
  product_name: string | null;
  price: PriceObservation | null;
  availability: Availability;
  availability_observed_on: string | null;
  offer_relation: string | null;
  offer_url: string | null;
  confidence: number | null;
  field_refs: Partial<Record<ItemField, FactRef>>;
};

export type PriceBand = { min_minor: number; max_minor: number };

export type BrandSummary = {
  id: string;
  name: string;
  name_zh: string | null;
  country: string | null;
  tier: number | null;
  price_band_cny: PriceBand | null;
  top_style_tags: StyleAxis[];
  scene_tags: KbScene[];
  categories: KbCategory[];
  citation_ids: string[];
};

export type BrandMatch = {
  brand: BrandSummary;
  score: number | null;
  basis: "editorial_override" | "vector";
  covered_categories: KbCategory[];
  citation_ids: string[];
};

export type EventSummary = {
  id: string;
  name: string;
  event_type: string;
  aliases: string[];
  date_start: string | null;
  date_end: string | null;
  city: string | null;
  country: string | null;
  venue: string | null;
  parent_event: EntityRef | null;
  people: EntityRef[];
  attendance_estimate: number | null;
  field_refs: Record<string, FactRef>;
};

export type PersonSummary = {
  id: string;
  entity_kind: "person" | "group";
  name: string;
  name_zh: string | null;
  group: EntityRef | null;
  look_count: number;
  top_style_tags: StyleAxis[];
};

export type TopicSignal = {
  key: string;
  kind: string;
  platform: string;
  value: number;
  approximate: boolean;
  observed_on: string;
  citation_ids: string[];
};

export type TopicCard = {
  id: string;
  name: string;
  topic_kind: "style" | "item" | "color" | "material";
  season: string | null;
  summary: string;
  style_tags: StyleAxis[];
  related_brands: EntityRef[];
  signals: TopicSignal[];
  citation_ids: string[];
};

export type TrendCard = {
  id: string;
  kind: "item" | "brand" | "look" | "person" | "event";
  entity_id: string | null;
  label: string;
  image_url: string | null;
  window_start: string;
  window_end_exclusive: string;
  metric: { type: "kb_look_mentions"; current: number; previous: number; growth_pct: number | null; state: "rising" | "steady" | "new" };
  score: number;
  citation_ids: string[];
};

export type Page<T> = { as_of: string; data: T[]; next_cursor: string | null; citations: Citation[] };

export type DupeOption = {
  level: "exact" | "similar" | "budget";
  kind: "product" | "original_release" | "brand_hint" | "search_hint";
  label: string;
  brand: EntityRef | null;
  product_id: string | null;
  url: string | null;
  price: PriceObservation | null;
  estimated_price_cny: (PriceBand & { basis: "editorial_band" }) | null;
  availability: string;
  availability_observed_on: string | null;
  offer_relation: string | null;
  keywords: { platform: "taobao" | "jd"; query: string }[];
  reason: string;
  citation_ids: string[];
};

export type WearStep = { action: "keep" | "replace" | "omit" | "add"; item_id: string | null; text: string; rule_id: string };
export type StylingNote = { key: string; kind: string; text: string; citation_ids: string[] };
export type MetricView = { key: string; kind: string; scope?: string; value: number; approximate: boolean; observed_on: string; citation_ids: string[] };

export type EntityCardEntry = {
  entity: EntityRef;
  aliases: string[];
  role: "subject" | "requested_event" | "parent_event" | "brand" | "group" | "topic";
  match: "exact" | "alias" | "contextual" | "fuzzy" | "thread";
  date_start: string | null;
  date_end: string | null;
  city: string | null;
  venue: string | null;
  citation_ids: string[];
};

export type AskBlock =
  | { type: "entity_card"; entities: EntityCardEntry[] }
  | {
      type: "status_note";
      code: "no_exact_evidence" | "partial_evidence" | "ambiguous" | "image_confirmation" | "no_results";
      message: string;
      scope: { person_id: string | null; event_id: string | null; date_from: string | null; date_to: string | null };
      candidates: EntityRef[];
      citation_ids: string[];
    }
  | { type: "summary"; text: string; generated_by: "rules" | "llm"; citation_ids: string[] }
  | {
      type: "recommendation";
      basis: "no_source" | "partial_source";
      title: string;
      text: string;
      items: { key: string; category: KbCategory; label: string; color: string | null; material: string | null }[];
      brands: EntityRef[];
      note: string;
      generated_by: "rules" | "llm";
      citation_ids: string[];
    }
  | {
      type: "look_breakdown";
      match: "exact" | "related";
      look: LookCard;
      items: ItemView[];
      styling_notes: StylingNote[];
      metrics: MetricView[];
      citation_ids: string[];
    }
  | { type: "brand_profile"; brand: BrandSummary; blurb: string | null; peers: BrandMatch[]; dupe_brands: BrandMatch[]; citation_ids: string[] }
  | {
      type: "brand_list";
      basis: "style" | "budget" | "scene";
      title: string;
      style: StyleAxis | null;
      scene: KbScene | null;
      category: KbCategory | null;
      budget_cny: number | null;
      brands: BrandMatch[];
      note: string;
      citation_ids: string[];
    }
  | {
      type: "topic";
      topic: TopicCard;
      how_to: { key: string; text: string }[];
      key_items: { key: string; category: KbCategory; subcategory: string; label: string }[];
    }
  | {
      type: "dupes";
      look_id: string | null;
      item_id: string | null;
      target: { category: KbCategory; subcategory: string; color: string | null; material: string | null; silhouette: string | null };
      alternatives: DupeOption[];
    }
  | {
      type: "wear_it";
      look_id: string | null;
      scene: KbScene;
      steps: WearStep[];
      check_status: "compatible" | "conditional_tension" | "hard_conflict" | "not_checked";
      generated_by?: "rules" | "llm";
      citation_ids: string[];
    }
  | { type: "trend_context"; cards: TopicCard[]; citation_ids: string[] }
  | { type: "follow_ups"; suggestions: { label: string; query: string }[] }
  | { type: "citations"; items: Citation[] };

export type AskProfile = {
  budget_cny?: number | null;
  scene?: KbScene | null;
  city?: string | null;
  height_cm?: number | null;
  fit_preference?: "relaxed" | "regular" | "fitted" | null;
};

export type AskRequest = {
  query: string;
  thread_id?: string | null;
  image_id?: string | null;
  client_turn_id?: string | null;
  profile?: AskProfile;
};

export type AskResponse = {
  thread_id: string;
  turn_id: string;
  as_of: string;
  mode: "rules" | "llm_assisted";
  blocks: AskBlock[];
};

export type FeedResponse = {
  as_of: string;
  hot_queries: { label: string; query: string }[];
  hero: LookCard | null;
  looks: LookCard[];
  topics: TopicCard[];
  people: PersonSummary[];
  brands: BrandSummary[];
  trends: { coverage: "ready" | "insufficient_coverage"; cards: TrendCard[] };
  citations: Citation[];
};

export type Channel = { key: string; label: string; kind: string; url: string | null };
export type SignatureItem = { key: string; category: KbCategory; subcategory: string; label: string };

export type BrandDetail = {
  as_of: string;
  brand: BrandSummary & {
    aliases: (string | { value: string; lang: string })[];
    style_vec: Partial<Record<StyleAxis, number>>;
    signature_items: SignatureItem[];
    palette: string[];
    channels_cn: Channel[];
    blurb: string | null;
    gender_focus: string | null;
    fit_profile: string[];
    buy_difficulty_cn: string | null;
    search_keywords_cn: string[];
    field_refs: Record<string, FactRef>;
  };
  peers: BrandMatch[];
  dupe_brands: BrandMatch[];
  people: { person: EntityRef; relation: "ambassador" | "frequent" | "worn"; citation_ids: string[] }[];
  look_samples: LookCard[];
  topics: TopicCard[];
  citations: Citation[];
};

export type PersonDetail = {
  as_of: string;
  person: {
    id: string;
    entity_kind: "person" | "group";
    name: string;
    name_zh: string | null;
    aliases: (string | { value: string; lang: string })[];
    group: EntityRef | null;
    role: string | null;
    style_vec: Partial<Record<StyleAxis, number>>;
    brand_links: { brand: EntityRef; relation: string; citation_ids: string[] }[];
    citation_ids: string[];
  };
  members: EntityRef[];
  worn_brands: { brand: EntityRef; look_count: number; citation_ids: string[] }[];
  recent_looks: LookCard[];
  recent_events: EventSummary[];
  citations: Citation[];
};

export type LookDetail = {
  as_of: string;
  look: LookCard;
  person: EntityRef;
  event: EventSummary | null;
  items: ItemView[];
  styling_notes: StylingNote[];
  metrics: MetricView[];
  dupes: { item_id: string; alternatives: DupeOption[] }[];
  wear_it: { scene: KbScene; steps: WearStep[] } | null;
  citations: Citation[];
};

export type EventDetail = { as_of: string; event: EventSummary; child_events: EventSummary[]; recent_looks: LookCard[]; citations: Citation[] };

export type TopicDetail = {
  as_of: string;
  topic: TopicCard;
  how_to: { key: string; text: string }[];
  key_items: { key: string; category: KbCategory; subcategory: string; label: string }[];
  looks: LookCard[];
  brands: BrandSummary[];
  citations: Citation[];
};

export type SearchHit = {
  kind: string;
  id: string;
  label: string;
  subtitle: string | null;
  matched_alias: string | null;
  match: "exact" | "prefix" | "fuzzy";
  href: string;
  citation_ids: string[];
};

export type ImageObservation = {
  brand_hint?: string | null;
  observation_id: string;
  category: KbCategory | null;
  subcategory: string | null;
  colors: { name: string; hex: string }[];
  material: string | null;
  silhouette: string | null;
  details: string[];
  bbox: [number, number, number, number] | null;
  confidence: number | null;
  evidence: "image_inferred" | "user_described";
  needs_confirmation: boolean;
  brand_candidates: { brand: EntityRef; score: number; citation_ids: string[]; basis: string }[];
};

export type ImageParse = {
  image_id: string;
  expires_at: string;
  version: number;
  mode: "vlm" | "palette" | "local";
  palette: string[];
  items: ImageObservation[];
  questions: { observation_id: string; field: string; prompt: string }[];
};

export type ScanShape = { category: KbCategory; subcategory: string; label: string };
export type ScanOptions = { web_enabled: boolean; taobao_enabled: boolean; shapes: ScanShape[]; colors: string[]; details: string[] };
export type ScanSearch = Omit<ScanShape, "label"> & {
  use_brand: boolean; version: number; observation_id: string; color: string | null;
  details: string[]; budget_cny: number | null;
};
type StylingPiece = { name: string; hex: string };
export type ScanStyling = {
  style: string; cut: string; focus: string;
  looks: { title: string; pieces: StylingPiece[]; reason: string; swap: StylingPiece; compare: string }[];
};
export type ScanResults = {
  styling: ScanStyling;
  queries: { kind: "precise" | "broad"; text: string }[];
  products: [];
};
export type WebSource = { domain: string; title: string; url: string; matches: string[]; thumbnail: string | null };

export type TaobaoProduct = { title: string; price_cny: number; url: string; image_url: string | null };
