// Mirrors docs/SPEC.md §2–§4. Keep field names identical to the API (snake_case).
import type { Shape, Texture } from "@/components/garments/types";

export type StyleKey =
  | "urban_minimal"
  | "avant_romantic"
  | "quiet_luxury"
  | "retro"
  | "street"
  | "athleisure"
  | "preppy"
  | "utility";

export type Scene =
  | "commute"
  | "date"
  | "concert"
  | "interview"
  | "weekend"
  | "travel"
  | "party"
  | "campus";

export type Slot = "outer" | "top" | "bottom" | "onepiece" | "shoes";
export type Evidence = "verified" | "user_described" | "image_inferred" | "unknown";
export type CheckStatus = "compatible" | "conditional_tension" | "hard_conflict";
export type Tier = "safe" | "personal" | "breakthrough";
export type StyleMix = Partial<Record<StyleKey, number>>;

export type Evidenced<T> = { value: T | null; evidence: Evidence };

export type Item = {
  id: string;
  name: string;
  name_en: string;
  category: Slot;
  color: { name: string; hex: string; family: string };
  pattern: "solid" | "stripe" | "check" | "print";
  silhouette: string;
  materials: {
    composition: Evidenced<string>;
    weave: Evidenced<string>;
    sheen: Evidenced<"matte" | "soft" | "high">;
    weight: Evidenced<"light" | "mid" | "heavy">;
    drape: Evidenced<"fluid" | "medium" | "stiff">;
    structure: Evidenced<"structured" | "soft" | "unstructured">;
  };
  warmth: number;
  formality: number;
  styles: StyleMix;
  occasions: Scene[];
  seasons: string[];
  render: { shape: Shape; texture: Texture; length?: string };
  tags: string[];
};

export type LookItem = { slot: Slot; item: Item; locked: boolean; role: "core" | "support" };

export type CheckNote = { status: CheckStatus; text: string; item_ids: string[] };

export type Weather = {
  city: string;
  temp_c: number;
  condition: "sunny" | "cloudy" | "rain" | "wind" | "snow";
  label: string;
};

export type Look = {
  id: string;
  version: number;
  parent_id: string | null;
  tier: Tier;
  title: string;
  target_style: { key: StyleKey; label: string; mix: StyleMix };
  formula: string;
  items: LookItem[];
  core_item_id: string;
  material_relations: { a: string; b: string; kind: string; text: string }[];
  swap_suggestion: { slot: Slot; from_id: string; to: Item; reason: string };
  details: {
    silhouette: string;
    layering: string;
    occasions: Scene[];
    material_evidence: { item_id: string; attribute: string; value: string | null; evidence: Evidence }[];
  };
  check: { status: CheckStatus; notes: CheckNote[] };
  score: { total: number; breakdown: Record<string, number> };
  palette: string[];
  charter: { series: StyleKey; version: string };
  context: { scene: Scene | null; weather: Weather | null };
};

export type MemoryScope = "today" | "long_term" | "explore";
export type Memory = {
  id: string;
  text: string;
  scope: MemoryScope;
  constraint: { kind: string; value: string };
  expires_at: string | null;
  created_at: string;
  active: boolean;
};

export type StyleCard = {
  id: string;
  name: string;
  mix: StyleMix;
  keywords: string[];
  palette: string[];
  loved_materials: string[];
  avoid: string[];
  signature_formula: string;
  summary: string;
};

export type Reference = {
  id: string;
  title: string;
  source_type: "runway" | "street" | "brand" | "celebrity_style";
  caption: string;
  image_url: string;
  palette: string[];
  style_mix: StyleMix;
};

export type ParsedReference = {
  palette: string[];
  style_mix: StyleMix;
  detected_items: {
    category: Slot;
    shape: string;
    color: { name: string; hex: string };
    attributes: { attribute: string; value: string | null; evidence: Evidence }[];
  }[];
  questions: string[];
  source: { type: string; reference_id: string | null };
};

export type GenerateRequest = {
  source: {
    type: "reference" | "scene" | "muse" | "today";
    reference_id?: string;
    parsed?: ParsedReference;
    scene?: Scene;
  };
  style_mix: StyleMix;
  weather?: Weather;
  locked_item_ids?: string[];
  reject_item_ids?: string[];
  seed?: number;
};

export type GenerateResponse = {
  task_id: string;
  formulas: string[];
  looks: Look[];
  model: { engine: string; version: string; elapsed_ms: number };
};

export type Alternative = { item: Item; predicted: CheckStatus; reason: string };

export type ModifyResponse = {
  interpretation: {
    keep: Slot[];
    change: { slot: Slot; constraints: string[] }[];
    memory: Memory | null;
    engine: string;
  };
  look: Look;
  diff: { slot: Slot; from_id: string; to_id: string }[];
};

export type SavedState = "favorite" | "plan" | "worn";
export type InteractionType = SavedState | "reject" | "unfavorite";

export type MuseCard = { id: string; title: string; look: Look; style_mix: StyleMix; tags: string[] };
export type Vote = "like" | "dislike" | "try";

export type TodayResponse = {
  weather: Weather;
  scene_hint: Scene | null;
  look: Look;
  reasons: string[];
  memories_applied: Memory[];
};

export type Breakdown = {
  id: string;
  kind: "runway" | "celebrity_style" | "brand";
  title: string;
  subject: string;
  image_url: string;
  palette: string[];
  indicators: { material: string; weather: string; color: string; style: string; scene: string };
  lessons: string[];
  look: Look;
};

export type ExploreResponse = {
  series: { key: StyleKey; label: string; charter_version: string; week: string | number; looks: Look[] }[];
  hot_72h: { look: Look; rank: number; saves: number; remixes: number; grounded_critiques: number }[];
  breakdowns: Breakdown[];
};

export type Progress = {
  account_age_days: number;
  active_days_28: number;
  weeks_spanned: number;
  private_tasks: number;
  structured_critiques: number;
  safety_clear: boolean;
  thresholds: Record<string, number>;
  unlocked: boolean;
  next_steps: string[];
};

export type Charter = {
  series: StyleKey;
  label: string;
  version: string;
  target_scenes: string[];
  typical_combos: string[];
  counter_examples: string[];
  break_conditions: string[];
  review_notes: string | string[];
};
