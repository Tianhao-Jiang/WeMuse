import type { Availability, EvidenceGrade, KbCategory, KbScene, PriceObservation, StyleAxis } from "./kb-types";

export const AXIS_LABEL: Record<StyleAxis, string> = {
  quiet_luxury: "静奢",
  old_money: "老钱风",
  minimal: "极简",
  clean_fit: "Clean Fit",
  french_chic: "法式慵懒",
  korean_casual: "韩系",
  preppy: "学院 / Miu 系",
  office_siren: "智性职场",
  balletcore: "芭蕾风",
  sweet_cool: "甜酷",
  y2k: "千禧 Y2K",
  avant_garde: "先锋解构",
  grunge_rock: "废土摇滚",
  streetwear: "街头潮牌",
  workwear: "巴恩工装",
  gorpcore: "山系户外",
  techwear: "都市机能",
  athleisure: "运动休闲",
  new_chinese: "新中式",
  retro_glam: "复古摩登",
  dopamine: "多巴胺",
  boho_chic: "波西米亚",
  stage_party: "舞台派对",
  classic_luxury: "经典贵气",
};

export const axisLabel = (k: string) => AXIS_LABEL[k as StyleAxis] ?? k;

export const SCENE_LABEL_KB: Record<KbScene, string> = {
  commute: "通勤",
  date: "约会",
  concert: "演唱会",
  interview: "正式",
  weekend: "Citywalk",
  travel: "旅行",
  party: "派对",
  campus: "校园",
  airport: "机场",
  stage: "舞台",
  runway: "秀场",
  outdoor: "户外",
  sport: "运动",
  photo_shoot: "出片",
  other: "其他",
};
export const sceneLabel = (k: string | null | undefined) => (k ? SCENE_LABEL_KB[k as KbScene] ?? k : "");

export const CATEGORY_LABEL: Record<KbCategory, string> = {
  outer: "外套",
  top: "上衣",
  bottom: "下装",
  onepiece: "连衣裙",
  shoes: "鞋",
  bag: "包",
  accessory: "配饰",
};

const SUB: Record<string, string> = {
  coat_long: "长大衣", trench: "风衣", blazer: "西装", bomber: "飞行夹克", leather_jacket: "皮夹克",
  puffer: "羽绒服", denim_jacket: "牛仔夹克", cardigan: "开衫", shacket: "衬衫夹克",
  tee: "T 恤", shirt: "衬衫", knit_sweater: "针织衫", turtleneck: "高领针织", camisole: "吊带",
  hoodie: "卫衣", blouse: "衬衣", polo: "Polo",
  wide_trousers: "阔腿裤", straight_jeans: "直筒牛仔裤", slim_trousers: "窄脚裤", pleated_skirt: "百褶裙",
  slip_skirt: "斜裁裙", cargo_pants: "工装裤", shorts: "短裤", mini_skirt: "短裙",
  slip_dress: "吊带裙", shirt_dress: "衬衫裙", knit_dress: "针织裙", mini_dress: "短连衣裙",
  midi_dress: "中长连衣裙", maxi_dress: "长裙",
  loafers: "乐福鞋", sneakers: "运动鞋", chunky_sneakers: "厚底运动鞋", ankle_boots: "短靴",
  tall_boots: "长靴", pumps: "浅口鞋", mary_janes: "玛丽珍", derby: "德比鞋",
  // bags & accessories (KB only)
  crossbody_bag: "斜挎包", shoulder_bag: "单肩包", tote_bag: "托特包", tote: "托特包", handbag: "手提包", backpack: "双肩包",
  clutch: "手拿包", bucket_bag: "水桶包", wallet: "钱包", mini_bag: "迷你包",
  boston_bag: "波士顿包", hobo_bag: "月牙包", leather_bag: "皮革包",
  jewelry: "首饰", fine_jewelry: "高级珠宝", fur_stole: "皮草披肩",
  santa_hat: "圣诞帽", hat: "帽子", cap: "棒球帽", beanie: "针织帽", beret: "贝雷帽", headband: "发箍", hair_clip: "发夹",
  choker: "颈链", necklace: "项链", earrings: "耳饰", ring: "戒指", bracelet: "手链", brooch: "胸针", watch: "腕表",
  scarf: "围巾", belt: "腰带", sunglasses: "墨镜", gloves: "手套", tights: "连裤袜", socks: "袜子", leg_warmers: "袜套",
  ballet_flats: "芭蕾鞋", boots: "靴子", knee_boots: "及膝靴", sandals: "凉鞋", heels: "高跟鞋",
  vest: "马甲", knit_vest: "针织马甲", jacket: "夹克", coat: "大衣", parka: "派克大衣", fur_coat: "皮草外套",
  dress: "连衣裙", gown: "礼服", skirt: "半裙", jeans: "牛仔裤", trousers: "长裤", leggings: "打底裤",
};
export const subLabel = (category: string, sub: string) =>
  SUB[sub] ?? (sub && sub !== "other" ? sub.replace(/_/g, " ") : CATEGORY_LABEL[category as KbCategory] ?? category);

export const AVAILABILITY_LABEL: Record<Availability, string> = {
  unknown: "在售情况未知",
  preorder: "预售中",
  in_stock: "在售",
  sold_out: "售罄",
  archived: "已下架",
  custom_only: "定制款",
};

export const GRADE_ORDER: EvidenceGrade[] = ["verified", "reported", "community", "unverified"];

export const TIER_LABEL: Record<number, string> = {
  1: "平价",
  2: "进阶",
  3: "轻奢 / 设计师",
  4: "高端设计师",
  5: "奢侈",
};

const DECIMALS: Record<string, number> = { KRW: 0, JPY: 0, VND: 0, CNY: 2, USD: 2, EUR: 2, GBP: 2, HKD: 2 };
const SYMBOL: Record<string, string> = { KRW: "₩", JPY: "¥", CNY: "¥", USD: "$", EUR: "€", GBP: "£", HKD: "HK$", VND: "₫" };

export function formatPrice(p: PriceObservation) {
  const d = DECIMALS[p.currency] ?? 2;
  const major = p.amount_minor / 10 ** d;
  const n = major.toLocaleString("en-US", { maximumFractionDigits: d === 0 ? 0 : 0 });
  return `${p.approximate ? "约 " : ""}${SYMBOL[p.currency] ?? p.currency + " "}${n}`;
}

export function formatCnyBand(b: { min_minor: number; max_minor: number }) {
  const f = (m: number) => `¥${Math.round(m / 100).toLocaleString("en-US")}`;
  return b.min_minor === b.max_minor ? f(b.min_minor) : `${f(b.min_minor)}–${f(b.max_minor).slice(1)}`;
}

/** 2026-11-28 → 2026.11.28；区间写成 2026.08.07–08 */
export function formatDate(a: string | null, b?: string | null) {
  if (!a) return "";
  const A = a.replace(/-/g, ".");
  if (!b || b === a) return A;
  const [ya, ma] = a.split("-");
  const [yb, mb, db] = b.split("-");
  if (ya === yb && ma === mb) return `${A}–${db}`;
  if (ya === yb) return `${A}–${mb}.${db}`;
  return `${A}–${b.replace(/-/g, ".")}`;
}

export const COUNTRY_LABEL: Record<string, string> = {
  KR: "韩国", CN: "中国", US: "美国", FR: "法国", IT: "意大利", GB: "英国", JP: "日本", SE: "瑞典",
  DK: "丹麦", DE: "德国", ES: "西班牙", VN: "越南", CA: "加拿大", CH: "瑞士", HK: "中国香港", BE: "比利时", NL: "荷兰",
};
export const countryLabel = (c: string | null | undefined) => (c ? COUNTRY_LABEL[c] ?? c : "");

/** 1234 → 1,234；14.32 万；11 亿。Counts from reports are shown at most to two decimals. */
export function formatCount(n: number) {
  const trim = (x: number) => x.toFixed(2).replace(/\.?0+$/, "");
  if (n >= 1e8) return `${trim(n / 1e8)} 亿`;
  if (n >= 1e4) return `${trim(n / 1e4)} 万`;
  return n.toLocaleString("en-US");
}
