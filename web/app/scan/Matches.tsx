import { useEffect, useMemo, useState } from "react";
import { kb } from "@/lib/kb-api";
import { CATEGORY_LABEL } from "@/lib/kb-labels";
import type { ImageParse, KbCategory, ScanOptions, ScanResults, ScanSearch, ScanShape } from "@/lib/kb-types";
import { Icon } from "@/components/ui/Icon";
import { IntentSwitch, type Intent } from "./Intent";
import { Styling } from "./Styling";
import { Results } from "./Results";

const quickDetails: Record<string, string[]> = {
  outer: ["落肩", "双排扣", "收腰"], top: ["无袖", "扭结", "收腰", "圆领"],
  onepiece: ["无袖", "扭结", "收腰", "开衩"], bottom: ["高腰", "直筒", "阔腿"],
  bag: ["翻盖", "链条", "金属扣"], shoes: ["厚底", "尖头", "绑带"],
  accessory: ["金属扣", "链条"], tee: ["水洗", "压字", "短袖", "圆领"],
  leather_jacket: ["拉链", "短款", "翻领"], shirt: ["翻领", "条纹", "宽松"],
};
const fits: Record<string, string> = {
  oversized: "廓形", relaxed: "宽松", straight: "直筒", fitted: "修身",
  a_line: "A字", wide: "宽松", cropped: "短款",
};

function colorOf(hex: string) {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
  const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min;
  if (max < 48) return "黑色";
  if (d / max < .19 || (max < 110 && d <= 19 && r >= g && g >= b)) return max > 218 ? "白色" : max < 58 ? "黑色" : "灰色";
  const hue = ((max === r ? (g-b)/d : max === g ? (b-r)/d + 2 : (r-g)/d + 4) * 60 + 360) % 360;
  if (hue < 15 || hue > 340) return max < 142 ? "酒红色" : min > 120 ? "粉色" : "红色";
  if (hue < 55) return max < 150 ? "棕色" : min > 145 ? "米色" : d/max < .65 ? "卡其色" : hue < 38 ? "橙色" : "黄色";
  if (hue < 75) return "黄色";
  if (hue < 178) return "绿色";
  if (hue < 255) return max < 105 ? "藏蓝色" : min > 120 ? "浅蓝色" : "蓝色";
  return hue < 310 ? "紫色" : "粉色";
}

const swatches: Record<string, string> = {
  黑色: "#222222", 白色: "#FAFAFA", 灰色: "#808080", 米色: "#DCCDB2", 卡其色: "#9B876C",
  棕色: "#805B45", 蓝色: "#416898", 藏蓝色: "#222D48", 浅蓝色: "#9AB8D3", 红色: "#AB272E",
  酒红色: "#762C3E", 粉色: "#DB8C9E", 绿色: "#53765A", 紫色: "#806191", 黄色: "#DCB456",
  橙色: "#D78A48", 银色: "#B5BAC4", 金色: "#C6A460",
};

function toneOf(hex: string) {
  const rgb = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
  const [r, g, b] = rgb;
  const light = r * .213 + g * .715 + b * .072;
  const spread = Math.max(...rgb) - Math.min(...rgb);
  return [light < 85 ? "深色调" : light > 177 ? "浅色调" : "中间调",
    spread <= 23 ? "低饱和" : spread > 105 ? "鲜明色彩" : "柔和色彩"];
}

const select = "h-11 w-full min-w-0 rounded-[2px] border border-hair-2 bg-white px-2 text-[14px] text-ink";
const chip = "min-h-10 rounded-[2px] border border-hair-2 bg-white px-2 text-xs aria-pressed:border-ink aria-pressed:bg-ink aria-pressed:text-white";

export function Matches({ parsed, options, url, external, sample, intent, setIntent }: {
  sample: boolean; intent: Intent; setIntent: (intent: Intent) => void;
  parsed: ImageParse; options: ScanOptions; url: string; external: boolean;
}) {
  const item = parsed.items[0];
  const ambiguous = item.category === "onepiece" && item.subcategory === "other";
  const [shape, setShape] = useState<ScanShape | undefined>(() => ambiguous ? undefined : options.shapes.find(
    s => sample ? s.subcategory === "coat_long" : s.category === item.category && s.subcategory === (item.subcategory ?? "other"),
  ));
  const [color, setColor] = useState(() => sample ? "黑色" : colorOf(parsed.palette[0]));
  const [details, setDetails] = useState(() => [...new Set([
    ...item.details, fits[item.silhouette ?? ""], item.material ?? "",
  ])].filter(d => options.details.includes(d)).slice(0, 5));
  const [edited, setEdited] = useState(false);
  const [editing, setEditing] = useState(false);
  const hex = color && color !== colorOf(parsed.palette[0]) ? swatches[color] : parsed.palette[0];
  const [byBrand, setByBrand] = useState(Boolean(item.brand_hint));
  const [budget, setBudget] = useState<number | null>(null);
  const useBrand = byBrand;
  const sleeves = ["短袖", "长袖", "无袖"];
  const changeShape = (next: ScanShape) => {
    if (next === shape) return;
    setEdited(true);
    const keep = (category?: string) => category === "top" || category === "onepiece";
    if (!keep(shape?.category ?? item.category ?? undefined) || !keep(next.category)) setDetails([]);
    else if (["tank", "camisole", "slip_dress"].includes(next.subcategory)) {
      setDetails(details.filter(d => !["长袖", "短袖"].includes(d)));
    }
    setShape(next);
  };
  function addDetail(d: string) {
    setEdited(true);
    const group = [sleeves, ["纯色", "印花", "条纹", "格纹", "碎花", "波点", "豹纹"],
      ["圆领", "翻领", "高领", "V领", "方领", "立领"], ["修身", "宽松", "廓形"]].find(g => g.includes(d));
    setDetails([...details.filter(v => !group?.includes(v)), d]);
  }
  const suggestions = shape ? quickDetails[shape.subcategory] ?? quickDetails[shape.category] : [];
  const shortcuts = suggestions.filter(d => options.details.includes(d) && !details.includes(d) &&
    !(sleeves.includes(d) && details.some(v => sleeves.includes(v)))).slice(0, 3);
  const body = useMemo<ScanSearch | undefined>(() => shape && ({
    use_brand: useBrand, version: parsed.version, observation_id: item.observation_id,
    category: shape.category, subcategory: shape.subcategory, color: color || null, details, budget_cny: budget,
  }), [shape, color, details, budget, parsed.version, item.observation_id, useBrand]);
  const [state, setState] = useState<{ body?: ScanSearch; data?: ScanResults; error?: string }>({});
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    if (!body) return;
    const controller = new AbortController();
    setState({});
    kb.scanSearch(parsed.image_id, body, controller.signal).then(data => {
      if (!controller.signal.aborted) setState({ body, data });
    }).catch((e: Error) => {
      if (!controller.signal.aborted) setState({ body, error: e.message });
    });
    return () => controller.abort();
  }, [body, retry, parsed.image_id]);

  const current = state.body === body ? state.data : undefined;
  const title = shape ? color + shape.label : ambiguous ? "上衣还是连衣裙？" : "选择款式";
  return (
    <>
      <div className="mt-4 flex items-center gap-4">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={url} alt="当前选区" className="h-40 w-[33%] shrink-0 bg-paper-2 object-contain" />
        <div className="min-w-0 flex-1">
          <p className="meta text-graphite">{edited ? "单品词条 · 已调整" : sample ? "示例图 · 预设词条" : parsed.mode === "palette" ? "图中配色" : "单品词条"}</p>
          <h1 className="cn-title mt-1 break-words text-[23px]">{title}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-graphite" aria-label="配色词条">
            <span style={{backgroundColor: hex}} className="size-3 rounded-full border border-black/20" />
            {toneOf(hex).map(t => <span key={t}>{t}</span>)}
          </div>
          {!!details.length && <div aria-label="款式词条" className="mt-2 flex flex-wrap gap-1.5">
            {details.map(d => <span key={d} className="bg-paper-2 px-2 py-1 text-xs">{d}</span>)}
          </div>}
          {item.brand_hint && <p className="mt-2 break-words text-xs">衣身字样 · {item.brand_hint}</p>}
          {shape && <button className="inline-flex min-h-10 items-center gap-1 text-[13px] font-medium text-ink hover:underline underline-offset-4" aria-expanded={editing}
            onClick={() => setEditing(!editing)}>{editing ? "收起词条" : "修改词条"}<Icon name="chevron-down" size={15} className={editing ? "rotate-180" : ""} /></button>}
        </div>
      </div>
      {external && parsed.mode !== "vlm" && <p className="mt-2 text-xs text-graphite">已切换到本机识别，可手动补充细节。</p>}
      {(editing || (!shape && !ambiguous)) && (
          <div className="mt-3 grid grid-cols-[1.35fr_1fr] gap-1.5">
            <select className={select} aria-label="款式" value={shape ? options.shapes.indexOf(shape) : ""}
              onChange={e => changeShape(options.shapes[Number(e.target.value)])}>
              <option value="" disabled>选款式</option>
              {(Object.keys(CATEGORY_LABEL) as KbCategory[]).map(cat =>
                <optgroup key={cat} label={CATEGORY_LABEL[cat]}>
                  {options.shapes.map((s, i) => s.category === cat &&
                    <option key={i} value={i}>{s.subcategory === "other" ? "全部" : ""}{s.label}</option>)}
                </optgroup>)}
            </select>
            <select className={select} aria-label="主色" value={color} onChange={e => { setColor(e.target.value); setEdited(true); }}>
              <option value="">不限色</option>
              {options.colors.map(c => <option key={c}>{c}</option>)}
            </select>
          </div>
      )}
      {ambiguous && (!shape || ["top", "onepiece"].includes(shape.category)) && (
        <div className="mt-3">
          {!shape && <p className="mb-2 text-sm">下摆看不清时，先选想找的款式。</p>}
          <div className="grid grid-cols-2 gap-2">
            {(["top", "onepiece"] as const).map(cat => {
              const choice = options.shapes.find(s => s.category === cat && s.subcategory === "other");
              return choice && <button key={cat} className={chip} aria-pressed={shape?.category === cat}
                onClick={() => changeShape(choice)}>{cat === "top" ? "上衣" : "连衣裙"}</button>;
            })}
          </div>
        </div>
      )}
      {editing && shape && <div className="mt-4 flex flex-wrap gap-1.5">
        {details.map(d => <button key={d} aria-pressed="true" aria-label={"移除" + d} onClick={() => { setEdited(true); setDetails(details.filter(x => x !== d)); }} className={chip}>{d} ×</button>)}
        {details.length < 5 && shortcuts.map(d =>
          <button key={d} className={chip} onClick={() => addDetail(d)}>＋ {d}</button>)}
        {details.length < 5 && <select aria-label="添加细节" className={chip + " max-w-32"} value=""
          onChange={e => addDetail(e.target.value)}>
          <option value="" disabled>更多</option>
          {options.details.filter(d => !details.includes(d) && !shortcuts.includes(d)).map(d => <option key={d}>{d}</option>)}
        </select>}
      </div>}
      {shape && <IntentSwitch value={intent} onChange={setIntent} />}
      {body && state.body === body && state.error &&
        <button className="py-5 text-sm text-amber" onClick={() => setRetry(retry + 1)}>{state.error} 点此重试</button>}
      {body && !current && !state.error && <p role="status" className="py-6 text-sm text-graphite">正在整理单品信息…</p>}
      {shape && body && current && <>
        <div hidden={intent !== "style"}>
          <Styling data={current.styling} anchor={title} hex={hex} />
        </div>
        <div hidden={intent !== "search"}>
          <h2 className="cn-title mt-5 text-base">按词找款</h2>
          {item.brand_hint && <div className="mt-3 grid grid-cols-2 gap-2">
            <button className={chip} aria-pressed={useBrand} onClick={() => setByBrand(true)}>带品牌查出处</button>
            <button className={chip} aria-pressed={!useBrand} onClick={() => setByBrand(false)}>去掉品牌找平替</button>
          </div>}
          {options.taobao_enabled && <div className="mt-4 flex items-center gap-2 border-y border-hair py-3">
            <span className="shrink-0 text-xs text-graphite">联盟预算</span>
            <div className="grid flex-1 grid-cols-4 gap-1">
              {[null, 200, 500, 1000].map(n =>
                <button key={n ?? "all"} className={chip + " !px-0 font-mono"} aria-pressed={budget === n}
                  onClick={() => setBudget(n)}>{n ? "¥" + n : "不限"}</button>)}
            </div>
          </div>}
          <Results key={JSON.stringify(body)} data={current}
            web={options.web_enabled} taobao={options.taobao_enabled} imageId={parsed.image_id} body={body} />
        </div>
      </>}
    </>
  );
}
