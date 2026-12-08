# WeMuse SPEC · v0.1 (Demo)

> 需求与接口契约。Claude 写，Codex 照着实现，Antigravity 照着验收。
> 改接口先改这里，再改代码。字段名一律 `snake_case`，前端 TS 类型照抄本文件。

## 0. 产品一句话

面向「不太懂穿搭、想变好看 / 选择困难」的用户：从**一张参考图**或**一个穿衣场景**出发，
得到 **稳妥 · 个性 · 突破** 三套能解释、能替换的搭配。首版免登录移动 H5，
不做衣橱全量上传、不做配饰。冷启动用**滑动风格占比**，不弹问卷。

Demo 范围（S0 原型）：

| 模块 | Demo 要做到 |
| --- | --- |
| 为我复刻 Create | 上传参考图 / 选场景 → 选 3–5 风格并调占比 → 流式生成三套 → 锁定、替换、自然语言修改 → 收藏/计划穿/穿过 |
| 风格名片 Muse | 10 张授权示例图左右上滑（不喜欢/喜欢/想尝试）→ 生成可编辑、可下载的风格名片 → 一键按名片生成 |
| 今天穿什么 Today | 天气 + 场合 + 名片 + 偏好记忆 → 一套今日推荐，可换一套、可说「今天不想穿黑色」 |
| 探索 Explore | 两个系列（都市极简 / 先锋浪漫·材质实验）编辑周选、72h 热榜、学秀场/学风格拆解 |
| 我的 Me | 风格名片、偏好记忆（查看/纠正）、已保存造型、社区资格进度 |

## 1. 运行形态

- `web/`：Next.js 15 App Router + TypeScript + Tailwind v4 + framer-motion，端口 **3000**。
  `next.config` 把 `/api/*` rewrite 到 `http://127.0.0.1:8000/api/*`。
- `server/`：FastAPI 模块化单体 + SQLite（`DATABASE_URL` 可换 Postgres），端口 **8000**。
  无任何外部 key 也必须完整可跑（规则引擎）。设置 `WEMUSE_LLM=openai|gemini` 及对应 key 时才走 LLM 适配器。
- 会话：前端首次打开生成 UUID，所有请求带 header `X-WeMuse-Session: <uuid>`。服务端按 session 记交互与偏好。
- 时间：服务端默认时区 `Asia/Shanghai`。

## 2. 词表（Taxonomy，前后端共享，源文件 `server/app/data/taxonomy.json`）

**StyleKey**（8 个，label 为中文显示名）
`urban_minimal` 都市极简 · `avant_romantic` 先锋浪漫 · `quiet_luxury` 静奢 · `retro` 复古 ·
`street` 街头 · `athleisure` 运动休闲 · `preppy` 学院 · `utility` 机能工装

**Scene**：`commute` 通勤 · `date` 约会 · `concert` 演唱会 · `interview` 面试 · `weekend` 周末 · `travel` 旅行 · `party` 派对 · `campus` 校园

**Slot / Category**：`outer` 外套 · `top` 上装 · `bottom` 下装 · `onepiece` 连衣裙（占 top+bottom） · `shoes` 鞋

**Shape**（前端 SVG 平铺图用，`render.shape`）
- outer: `coat_long` `trench` `blazer` `bomber` `leather_jacket` `puffer` `denim_jacket` `cardigan` `shacket`
- top: `tee` `shirt` `knit_sweater` `turtleneck` `camisole` `hoodie` `blouse` `polo`
- bottom: `wide_trousers` `straight_jeans` `slim_trousers` `pleated_skirt` `slip_skirt` `cargo_pants` `shorts` `mini_skirt`
- onepiece: `slip_dress` `shirt_dress` `knit_dress`
- shoes: `loafers` `sneakers` `chunky_sneakers` `ankle_boots` `tall_boots` `pumps` `mary_janes` `derby`

**Texture**（`render.texture`）：`wool` `knit` `satin` `denim` `leather` `cotton` `linen` `nylon` `tweed` `corduroy` `sheer` `suede` `jersey`

**Evidence**（材质证据状态）：`verified` 已证实 · `user_described` 用户描述 · `image_inferred` 图片推测 · `unknown` 未知

**CheckStatus**：`compatible` · `conditional_tension` · `hard_conflict`

**Tier**：`safe` 稳妥 · `personal` 个性 · `breakthrough` 突破

## 3. 数据结构

```ts
type Evidenced<T> = { value: T | null; evidence: Evidence }

type Item = {
  id: string; name: string; name_en: string
  category: 'outer'|'top'|'bottom'|'onepiece'|'shoes'
  color: { name: string; hex: string; family: 'neutral'|'warm'|'cool'|'earth'|'bright'|'dark' }
  pattern: 'solid'|'stripe'|'check'|'print'
  silhouette: 'oversized'|'relaxed'|'straight'|'fitted'|'a_line'|'wide'|'cropped'
  materials: {
    composition: Evidenced<string>          // "羊毛 90% / 羊绒 10%"
    weave: Evidenced<string>                // "双面呢" "罗纹针织" "斜纹"
    sheen: Evidenced<'matte'|'soft'|'high'>
    weight: Evidenced<'light'|'mid'|'heavy'>
    drape: Evidenced<'fluid'|'medium'|'stiff'>
    structure: Evidenced<'structured'|'soft'|'unstructured'>
  }
  warmth: 1|2|3|4|5; formality: 1|2|3|4|5
  styles: Partial<Record<StyleKey, number>>   // 0–1
  occasions: Scene[]; seasons: ('spring'|'summer'|'autumn'|'winter')[]
  render: { shape: Shape; texture: Texture; length?: 'cropped'|'regular'|'long' }
  tags: string[]
}

type LookItem = { slot: Slot; item: Item; locked: boolean; role: 'core'|'support' }

type Look = {
  id: string; version: number; parent_id: string | null
  tier: Tier; title: string                       // "灰调通勤 · 软硬对照"
  target_style: { key: StyleKey; label: string; mix: Partial<Record<StyleKey, number>> }
  formula: string                                 // "长大衣 + 高领针织 + 阔腿西裤 + 乐福鞋"
  items: LookItem[]                               // 按 outer, top, bottom|onepiece, shoes 排序
  core_item_id: string
  material_relations: { a: string; b: string; kind: string; text: string }[]   // 恰好 2 条
  swap_suggestion: { slot: Slot; from_id: string; to: Item; reason: string }
  details: {
    silhouette: string; layering: string; occasions: Scene[]
    material_evidence: { item_id: string; attribute: string; value: string|null; evidence: Evidence }[]
  }
  check: { status: CheckStatus; notes: { status: CheckStatus; text: string; item_ids: string[] }[] }
  score: { total: number; breakdown: Record<'style'|'material'|'silhouette'|'preference'|'occasion'|'color'|'exploration', number> }
  palette: string[]                               // 3–5 hex
  charter: { series: StyleKey; version: string }  // 所用审美公约版本
  context: { scene: Scene|null; weather: Weather|null }
}

type Weather = { city: string; temp_c: number; condition: 'sunny'|'cloudy'|'rain'|'wind'|'snow'; label: string }

type Memory = {
  id: string; text: string                         // 原话
  scope: 'today'|'long_term'|'explore'
  constraint: { kind: 'avoid_color'|'avoid_material'|'avoid_shape'|'prefer_style'|'prefer_color'|'other'; value: string }
  expires_at: string|null; created_at: string; active: boolean
}

type StyleCard = {
  id: string; name: string                         // "冷调极简 · 材质控"
  mix: Partial<Record<StyleKey, number>>           // 和为 1
  keywords: string[]; palette: string[]
  loved_materials: string[]; avoid: string[]
  signature_formula: string; summary: string
}
```


```ts
type ParsedReference = {
  palette: string[]
  style_mix: Partial<Record<StyleKey, number>>
  detected_items: {
    category: Item['category']; shape: Shape
    color: { name: string; hex: string }
    attributes: {
      attribute: keyof Item['materials']; value: string | null; evidence: Evidence
    }[]
  }[]
  questions: string[]
  source: { type: 'upload'|'preset'; reference_id: string | null }
}
```

## 4. 接口（全部前缀 `/api`，JSON；错误统一 `{ "error": { "code": str, "message": str } }`）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | `{ ok: true, engine: "rules"|"llm", version }` |
| GET | `/meta` | 词表：styles[{key,label,label_en,blurb,swatch}], scenes[{key,label}], evidence, tiers |
| GET | `/items?category=&style=` | 单品目录（≥ 90 件，每个 category 都有足够替换候选） |
| GET | `/charters` | 两个系列的 Style Charter：`{series,label,version,target_scenes,typical_combos,counter_examples,break_conditions,review_notes}` |
| POST | `/references/parse` | multipart `file` 或 JSON `{ reference_id }` → `ParsedReference` |
| GET | `/references` | 预置参考图 8 张：`{id,title,source_type:'runway'|'street'|'brand'|'celebrity_style',caption,image_url,palette,style_mix}` |
| POST | `/looks/generate` | 见 4.1，返回三套 |
| POST | `/looks/generate/stream` | 同参数，SSE 流 |
| GET | `/looks/{id}` | 取单套 |
| GET | `/looks/{id}/alternatives?slot=` | 该位置 6–8 个候选：`[{ item, predicted: CheckStatus, reason }]` |
| POST | `/looks/{id}/swap` | `{ slot, item_id }` → 新 `Look`（version+1，parent_id=旧 id），并重新检查整套 |
| POST | `/looks/{id}/lock` | `{ item_id, locked }` → `Look` |
| POST | `/looks/{id}/modify` | `{ instruction }` → `{ interpretation, look, diff }`，见 4.2 |
| POST | `/interactions` | `{ look_id, type: 'favorite'|'plan'|'worn'|'reject'|'unfavorite', note? }` → `{ ok, saved_state }` |
| GET | `/me/looks?state=favorite|plan|worn` | 已保存造型 |
| GET | `/muse/deck` | 10 张卡：`{id,title,look,style_mix,tags}`（look 为完整 Look，用平铺图渲染） |
| POST | `/muse/card` | `{ votes:[{card_id, vote:'like'|'dislike'|'try'}], slider_mix? }` → `StyleCard` |
| GET/PUT | `/me/style-card` | 读/存当前名片（PUT 接受编辑后的 StyleCard） |
| GET | `/me/memories` | `Memory[]` |
| POST | `/me/memories` | `{ text }` → 解析出 `Memory`（规则：含「今天/今日」→ today，次日 0 点过期；「一直/从不/再也不/永远」→ long_term；「想试/试试/想尝试」→ explore） |
| PATCH/DELETE | `/me/memories/{id}` | 纠正 scope / active，或删除 |
| GET | `/today?city=Beijing&seed=0` | `{ weather, scene_hint, look, reasons: string[], memories_applied: Memory[] }`；天气 demo 用固定季节模型（12 月北京 2°C 晴） |
| GET | `/explore` | `{ series:[{key,label,charter_version,week,looks: Look[4]}], hot_72h:[{look, rank, saves, remixes, grounded_critiques}], breakdowns: Breakdown[] }` |
| GET | `/explore/breakdowns/{id}` | `Breakdown = {id,kind:'runway'|'celebrity_style'|'brand',title,subject,image_url,palette,indicators:{material,weather,color,style,scene},lessons:string[],look:Look}` |
| GET | `/me/progress` | 社区资格：`{ account_age_days, active_days_28, weeks_spanned, private_tasks, structured_critiques, safety_clear, thresholds:{...}, unlocked, next_steps:string[] }` |

### 4.1 生成请求

```json
{
  "source": { "type": "reference"|"scene"|"muse"|"today", "reference_id": "ref_01", "parsed": { }, "scene": "commute" },
  "style_mix": { "urban_minimal": 0.5, "avant_romantic": 0.3, "quiet_luxury": 0.2 },
  "weather": { "city": "Beijing", "temp_c": 2, "condition": "sunny", "label": "晴 2°C" },
  "locked_item_ids": [], "reject_item_ids": [],
  "seed": 0
}
```
返回 `{ task_id, formulas: string[3], looks: Look[3], model: { engine, version, elapsed_ms } }`。
三套必须 tier 各不相同、核心单品互不相同。`seed` 可选，用于「换一批」：同输入同 seed 结果稳定，换 seed 结果明显不同。

SSE（`text/event-stream`）事件顺序：`parsed` → `formula` ×3（`{tier, formula}`）→ `look` ×3（`Look`）→ `done`（`{task_id, elapsed_ms}`）。
每个事件之间服务端 sleep `WEMUSE_STREAM_DELAY_MS`（默认 350ms），用来演示「先返回文字公式，再补图」。

### 4.2 自然语言修改

`"保留外套，换成适合通勤的鞋"` →
```json
{ "interpretation": { "keep": ["outer"], "change": [{ "slot": "shoes", "constraints": ["scene:commute"] }], "memory": null, "engine": "rules" },
  "look": { }, "diff": [{ "slot": "shoes", "from_id": "...", "to_id": "..." }] }
```
规则解析需覆盖：保留/留着/不动 + 部位词；换/换成/换一双/换件 + 部位词；场合词；颜色词（黑/白/灰/驼/藏青/酒红…）；
「暖和一点」(warmth+1)、「正式一点」(formality+1)、「亮一点/低调一点」(sheen)；「不要黑色」同时生成 today 记忆。
无法解析时返回 400 `{code:"unparsed", message:"没太听懂…"}` 并给 3 个示例。

## 5. 推荐引擎（`server/app/engine/`）

1. **parse**：抽目标风格、场合、锁定单品、拒绝项；材质属性逐项带 evidence。上传图片用 Pillow 量化取 5 色主色板（真实计算），风格按色板+用户占比推测，属性一律 `image_inferred`。
2. **filter & recall**：先过滤硬约束（温度对应的 warmth 下限、雨雪禁 `suede`/露趾、面试 formality≥3、长期记忆禁用项、`reject_item_ids`），再从目录与风格模板召回候选。
3. **check**：依次判断 面料质感关系 → 版型叠穿松量 → 面料与风格/场合 → 比例与视觉重心。例：厚针织 + 修身西装 → `conditional_tension`「须复核外套袖口余量」；两件 `sheen=high` → `conditional_tension`，需主次解释；温度不够 → `hard_conflict`。
4. **rank & explain**：七项加权（style/material/silhouette/preference/occasion/color/exploration），按 tier 调权：safe 低探索高公约吻合；personal 贴用户次要风格；breakthrough 跨风格并写衔接依据。每条解释引用 Charter 版本。

## 6. 非功能

- 生成首个可用结果 < 1.5s（规则引擎），SSE 全部完成 < 3s。
- 所有中文文案自然、像编辑写的，不要 AI 腔（禁止「赋能」「打造」「完美」「绝绝子」）。
- 隐私：不落原图到仓库；上传图存 `server/var/uploads/`（gitignored），埋点不含原图与正文。
