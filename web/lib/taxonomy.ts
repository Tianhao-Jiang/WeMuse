import type { CheckStatus, Evidence, MemoryScope, Scene, Slot, StyleKey, StyleMix, Tier, Weather } from "./types";

// Static mirror of server taxonomy so first paint never waits on /api/meta.
export const STYLES: { key: StyleKey; label: string; en: string; blurb: string; swatch: string[]; chart: string }[] = [
  { key: "urban_minimal", label: "都市极简", en: "Urban Minimal", blurb: "灰黑白驼，线条干净，靠剪裁说话", swatch: ["#2B2B2A", "#8C8A85", "#E9E5DD", "#B5A58C"], chart: "#2B2B2A" },
  { key: "avant_romantic", label: "先锋浪漫", en: "Avant Romantic", blurb: "缎面、网纱、粗针混在一起，柔与硬对撞", swatch: ["#3A2A2E", "#B9A3A0", "#E8DCCF", "#7A1F2B"], chart: "#7A3550" },
  { key: "quiet_luxury", label: "静奢", en: "Quiet Luxury", blurb: "好面料不出声，羊绒、驼色、奶油白", swatch: ["#C2A57E", "#EDE3D2", "#6F5B45", "#2F2A26"], chart: "#C2A57E" },
  { key: "retro", label: "复古", en: "Retro", blurb: "灯芯绒、条纹、直筒牛仔，有点旧但很稳", swatch: ["#7B4B2A", "#C89B5E", "#2F3F5C", "#E6D8BD"], chart: "#8A5A2B" },
  { key: "street", label: "街头", en: "Street", blurb: "皮衣卫衣工装裤，比例夸张，鞋要厚", swatch: ["#151515", "#5C5F52", "#C7C2B8", "#9E2B25"], chart: "#A3261B" },
  { key: "athleisure", label: "运动休闲", en: "Athleisure", blurb: "软壳、针织、跑鞋，舒服但不邋遢", swatch: ["#3D4A4F", "#A8B0A9", "#E6E4DE", "#4E6B57"], chart: "#5E7F69" },
  { key: "preppy", label: "学院", en: "Preppy", blurb: "藏青西装、衬衫、百褶裙，规矩里带点俏", swatch: ["#1F2A44", "#F1EEE6", "#8A2E2E", "#9BA38C"], chart: "#24325A" },
  { key: "utility", label: "机能工装", en: "Utility", blurb: "口袋、尼龙、卡其，功能感先行", swatch: ["#5D5A3F", "#2C2E2B", "#A9A28A", "#C46A2B"], chart: "#C47A2B" },
];

/** Text colour that stays legible on a given chart fill. */
export function inkOn(hex: string): string {
  const n = parseInt(hex.replace("#", ""), 16);
  const r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
  return 0.299 * r + 0.587 * g + 0.114 * b > 150 ? "#141414" : "#F3F0EA";
}

export const STYLE_BY_KEY = Object.fromEntries(STYLES.map((s) => [s.key, s])) as Record<StyleKey, (typeof STYLES)[number]>;

export const SCENES: { key: Scene; label: string; en: string; hint: string }[] = [
  { key: "commute", label: "通勤", en: "Commute", hint: "地铁 + 会议室" },
  { key: "date", label: "约会", en: "Date", hint: "晚餐、看展" },
  { key: "concert", label: "演唱会", en: "Concert", hint: "站一晚、要出片" },
  { key: "interview", label: "面试", en: "Interview", hint: "体面但别用力" },
  { key: "weekend", label: "周末", en: "Weekend", hint: "咖啡、闲逛" },
  { key: "travel", label: "旅行", en: "Travel", hint: "久坐、多走" },
  { key: "party", label: "派对", en: "Party", hint: "灯光下的质感" },
  { key: "campus", label: "校园", en: "Campus", hint: "上课到社团" },
];
export const SCENE_LABEL = Object.fromEntries(SCENES.map((s) => [s.key, s.label])) as Record<Scene, string>;

export const TIERS: Record<Tier, { label: string; en: string; index: string; tone: string }> = {
  safe: { label: "稳妥", en: "Safe", index: "01", tone: "var(--ink)" },
  personal: { label: "个性", en: "Personal", index: "02", tone: "var(--olive)" },
  breakthrough: { label: "突破", en: "Breakthrough", index: "03", tone: "var(--lacquer)" },
};

export const CHECK: Record<CheckStatus, { label: string; short: string; tone: string }> = {
  compatible: { label: "整套成立", short: "成立", tone: "var(--ink)" },
  conditional_tension: { label: "有条件成立", short: "张力", tone: "var(--ochre)" },
  hard_conflict: { label: "存在硬冲突", short: "冲突", tone: "var(--lacquer)" },
};

export const EVIDENCE: Record<Evidence, { label: string; hint: string }> = {
  verified: { label: "已证实", hint: "洗标或可信规格" },
  user_described: { label: "用户描述", hint: "来自你的描述" },
  image_inferred: { label: "图片推测", hint: "从照片判断，可能有误" },
  unknown: { label: "未知", hint: "暂无证据" },
};

export const SLOT_LABEL: Record<Slot, string> = {
  outer: "外套",
  top: "上装",
  bottom: "下装",
  onepiece: "连衣裙",
  shoes: "鞋",
};

export const SCOPE_LABEL: Record<MemoryScope, { label: string; hint: string }> = {
  today: { label: "仅今天", hint: "明早自动失效" },
  long_term: { label: "长期", hint: "每次推荐都遵守" },
  explore: { label: "想尝试", hint: "提高探索权重" },
};

export const ATTRIBUTE_LABEL: Record<string, string> = {
  composition: "成分",
  weave: "组织",
  sheen: "光泽",
  weight: "厚薄",
  drape: "垂坠",
  structure: "挺括",
};

export const VALUE_LABEL: Record<string, string> = {
  matte: "哑光",
  soft: "柔光",
  high: "高光",
  light: "轻薄",
  mid: "适中",
  heavy: "厚重",
  fluid: "流动",
  medium: "适中",
  stiff: "硬挺",
  structured: "挺括",
  unstructured: "无结构",
};

const ATTR_VALUE_LABEL: Record<string, Record<string, string>> = {
  sheen: { matte: "哑光", soft: "柔光", high: "高光" },
  weight: { light: "轻薄", mid: "适中", heavy: "厚重" },
  drape: { fluid: "流动", medium: "适中", stiff: "硬挺" },
  structure: { structured: "挺括", soft: "柔软", unstructured: "无结构" },
};

/** Value labels depend on the attribute: "soft" sheen is 柔光, "soft" structure is 柔软. */
export function formatAttrValue(attribute: string, value: string | null | undefined): string {
  if (!value) return "未知";
  return ATTR_VALUE_LABEL[attribute]?.[value] ?? value;
}

export const RELATION_LABEL: Record<string, string> = {
  matte_vs_sheen: "哑光 × 光泽",
  soft_vs_structured: "柔软 × 挺括",
  fluid_vs_stiff: "垂坠 × 硬挺",
  texture_echo: "肌理呼应",
  weight_balance: "轻重平衡",
  texture_contrast: "肌理对照",
  surface_transition: "表面过渡",
};

const CITY_CN: Record<string, string> = { Beijing: "北京", Shanghai: "上海", Guangzhou: "广州", Shenzhen: "深圳" };
export const cityLabel = (c: string) => CITY_CN[c] ?? c;

export const WEATHER_PRESETS: Weather[] = [
  { city: "北京", temp_c: 2, condition: "sunny", label: "晴 2°C" },
  { city: "北京", temp_c: 9, condition: "wind", label: "大风 9°C" },
  { city: "上海", temp_c: 12, condition: "rain", label: "小雨 12°C" },
  { city: "广州", temp_c: 22, condition: "cloudy", label: "多云 22°C" },
];

export function normalizeMix(mix: StyleMix): StyleMix {
  const entries = Object.entries(mix).filter(([, v]) => (v ?? 0) > 0) as [StyleKey, number][];
  const total = entries.reduce((s, [, v]) => s + v, 0);
  if (!total) return {};
  return Object.fromEntries(entries.map(([k, v]) => [k, v / total]));
}

export function sortedMix(mix: StyleMix): [StyleKey, number][] {
  return (Object.entries(mix) as [StyleKey, number][]).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]);
}

export function describeMix(mix: StyleMix): string {
  const parts = sortedMix(normalizeMix(mix));
  if (!parts.length) return "还没有设定风格。";
  const pct = (v: number) => `${Math.round(v * 100)}%`;
  const [a, b, c] = parts;
  let s = `以${STYLE_BY_KEY[a[0]].label}（${pct(a[1])}）为底`;
  if (b) s += `，用${STYLE_BY_KEY[b[0]].label}（${pct(b[1])}）制造记忆点`;
  if (c) s += `，${STYLE_BY_KEY[c[0]].label}（${pct(c[1])}）负责收住质感`;
  if (parts.length > 3) s += `，其余做点缀`;
  return s + "。";
}

export const DEFAULT_MIX: StyleMix = { urban_minimal: 0.45, avant_romantic: 0.3, quiet_luxury: 0.25 };
