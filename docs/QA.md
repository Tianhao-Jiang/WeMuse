# WeMuse 验收与审阅报告（S0 Demo）

- **验收环境**：Chromium Headless，移动 H5 视口 `390×844`（`Asia/Shanghai`），前端 `http://localhost:3000`，后端 `http://localhost:8000`（纯规则引擎 `engine=rules`，无外部 API Key）
- **审阅基线**：`docs/SPEC.md` v0.1、`REVIEW.md`、`AGENTS.md`
- **自动化基线**：后端 `pytest -q` **57 passed**；全 7 步主路径走查 **0 Console Error / 0 Page Error / 0 失败网络请求**；全部 17 张页面截图在 390px 宽下 `scrollWidth === 390`（无横向溢出）。

---

## 一、总评

WeMuse S0 Demo 已经完整跑通「冷启动设定占比 → 参考图/场景流式复刻 → 锁定/替换/自然语言微调 → 风格名片 → 今日推荐 → 探索与我的」全部 7 条核心路径，无外部 Key 也能稳定输出可解释的三套差异方案，且 SSE 先出公式、后补拼图的节奏体感清晰。视觉上采用了暖纸色噪点底、衬线中英文混排、发丝线与自绘 SVG 平铺单品图，整体有克制的时装志气质，明显摆脱了常见的「AI 渐变紫卡片」模板味。本次验收未发现阻断发布（Blocker）的问题，但定位出 **7 条重要问题**（主要集中在「今日推荐」快捷需求按钮静默不生效、自然语言「亮一点」理解标签反向、`soft` 材质值错译、两处色值对比度低于 4.5:1、以及 4 件套拼图 `03` 号被外套遮挡）与 **8 条体验/审美打磨建议**。修复这 7 条重要问题后，即可作为高质量 S0 原型对外演示。

---

## 二、主路径验收表（390×844）

| 步骤 | 路径与操作 | 结果 | 关键实测观察 | 截图 |
| --- | --- | --- | --- | --- |
| 1 | `/onboarding`：选 3 种风格 → 拖动色块分界 + 滑杆调占比 → 开始复刻 | **通过**（有细节优化项） | 3 选态、分界线拖拽与滑杆联动流畅，底部「读出来是这样」实时更新为自然中文；18% 窄色块下标签截断且手柄紧贴数字（见 N-4） | [01-onboarding.png](qa/01-onboarding.png)、[02-mix.png](qa/02-mix.png) |
| 2 | `/create`：选预置参考图 → 生成三套 → 观察 SSE 流式过程 → 左右滑三套 → 展开详情 → 点「换上」 | **通过**（有 2 项问题） | 8 张预置参考图全部正常加载（1200×1500）；约 0.94s 先打出第 1 条公式、2.99s 全部完成，三套 tier 与核心单品互不重复；点「换上」后整套重检成立，但会令已展开的详情折叠（N-1），且 `03` 号被外套盖住（M-6） | [03-create-ref.png](qa/03-create-ref.png)、[04-create-streaming.png](qa/04-create-streaming.png)、[05-create-results.png](qa/05-create-results.png)、[06-create-details-swap.png](qa/06-create-details-swap.png) |
| 3 | `/looks/[id]`：锁定外套 → 抽屉换鞋 → 输入「保留外套，换成适合通勤的鞋」→ 看理解与 diff → 撤销 → 收藏/计划穿 | **通过**（有 3 项问题） | 锁定后外套替换按钮禁用且 NL 修改后外套未被替换；理解胶囊与红圈高亮明确；版本从 `v2→v3→v4` 成功撤销回 `v2→v3`；但抽屉与单品行证据仅用 8px 圆点无图例（M-5），输入「亮一点」标签会反显（M-2），取消「计划穿」不同步后端（M-7） | [07-look-swap-sheet.png](qa/07-look-swap-sheet.png)、[08-look-modify.png](qa/08-look-modify.png) |
| 4 | `/create`：切「一个场景」→ 选面试 → 生成并检查正式度 | **通过**（有 1 项优化） | 三套单品正式度均 ≥ 3、平均正式度 `4.75 / 4.00 / 4.00`；个性档含直筒牛仔裤被准确标为 `conditional_tension` 而非 `compatible`；但稳妥与个性两套共享同外套导致标题同名「藏青面试 · 长大衣」（N-6） | [09-create-interview.png](qa/09-create-interview.png) |
| 5 | `/muse`：开始 → 滑完 10 张（右/左/上）→ 看名片 → 添加关键词「利落剪裁」→ 保存 → 按名片生成三套 | **通过** | 真拖拽右滑与按钮左/右/上滑流畅，生成黑底织边风格名片「冷调极简 · 旧色细节」，新增关键词并保存生效，一键跳转 `/create?source=muse` 成功流式生成三套 | [10-muse-swipe.png](qa/10-muse-swipe.png)、[11-muse-card.png](qa/11-muse-card.png) |
| 6 | `/`（今日）：看推荐 → 输入「今天不想穿黑色」→ 确认无黑单品 → 换一套 | **部分通过**（输入禁黑通过；3 个快捷词失效） | 输入「今天不想穿黑色」后记为 `today`（次日 `00:00` 过期），换套前后均无黑色单品且显示「已遵守」；但同卡片的其余 3 个快捷词（`今天要见客户`/`想暖和一点`/`想试试复古`）在后端均未生效（M-1） | [12-today.png](qa/12-today.png) |
| 7 | `/explore`（三 Tab + 拆解详情）与 `/me`（改记忆 scope、已保存、社区资格） | **通过**（有细节优化项） | 周选/热榜/学秀场切换顺畅，拆解页五维度与平价单品完整；`/me` 成功将「今天不想穿黑色」从「仅今天」改为「长期」，已保存收藏/计划穿各 1 套，资格进度条清晰；但 72h 热榜冷启动全 0（N-3） | [13-explore-picks.png](qa/13-explore-picks.png)、[14-explore-hot.png](qa/14-explore-hot.png)、[15-explore-breakdown.png](qa/15-explore-breakdown.png)、[16-me.png](qa/16-me.png)、[17-me-progress.png](qa/17-me-progress.png) |

---

## 三、问题清单（按严重度排序）

> 注：按团队同步，触控目标 < 40px（Claude 已通过 `.hit` 补足）及替换高亮时长问题不重复列入。

### 阻断（Blocker）— 0 条

本次走查与代码审阅未命中 `REVIEW.md` 阻断红线。

---

### 重要（Major）— 7 条

#### M-1 · 「今日推荐」4 个快捷需求按钮中 3 个点击后静默失效，且「想暖和一点」被误记为长期记忆
- **位置**：`web/app/page.tsx:17`、`server/app/engine/memory.py:133-152`、`server/app/api/discovery.py:61-65`
- **现象与复现**：
  1. 打开 `/`，在「今天有什么讲究」卡片依次点击 4 个快捷词；
  2. 实测 API 返回与 `/api/today` 行为：
     - 「今天不想穿黑色」→ `scope=today, kind=avoid_color, value=黑` → **生效**；
     - 「今天要见客户」→ `scope=today, kind=other` → 被 `discovery.py:64` 的 `memory.constraint.kind != "other"` 过滤，**不生效**；
     - 「想暖和一点」→ 因不含「今天」且无否定词，落入 `memory.py:143` 记为 **`scope=long_term`、`kind=other`**，既违背「今天有什么讲究」的当日语境，又被 `/api/today` **静默忽略**；
     - 「想试试复古」→ `scope=explore, kind=prefer_style, value=retro` → 被 `discovery.py:64` 的 `memory.scope in {"today", "long_term"}` 过滤，**不生效**。
  3. 界面弹出「记住了」并重载推荐，但推荐单品与 `memories_applied` 毫无变化。
- **建议改法**：
  1. 在 `memory.py` 与 `discovery.py` 中补齐对 `explore` 风格偏好和「见客户（提高正式度）/ 暖和一点（提高保暖下限）」的处理，或将 `/` 的 4 个快捷词先调整为引擎 100% 支持的当日约束（如「今天不想穿黑色」「今天想穿浅色」「今天不想穿牛仔」「今天想穿燕麦色」）；
  2. 在「今天有什么讲究」提交时，若用户输入未显式含「一直/从不/想试」，应按当日（`today`）解析而非落为 `long_term`。

✅ 已修复（Codex） 无明确时效的输入默认当日生效。今日推荐与生成共用正式度、保暖度筛选及探索风格权重，`memories_applied` 返回参与推荐的记忆。

#### M-2 · 自然语言修改「亮一点」的理解胶囊反向显示为「低调一点」，且部分约束泄漏英文原值
- **位置**：`web/components/look/ModifyBar.tsx:15-24` 对照 `server/app/engine/nl.py:58-61`
- **现象与复现**：
  1. 在 `/looks/[id]` 底部输入「亮一点」发送；
  2. 后端 `nl.py:58` 返回 `{"slot": "outer", "constraints": ["sheen:up"]}`，并正确向高光泽单品替换；
  3. 但前端 `ModifyBar.tsx:22` 判断 `v === "high" || v.startsWith("+") ? "亮一点" : "低调一点"`，对 `"up"` 走了 `else` 分支，页面胶囊反向展示为 **「换外套 · 低调一点」**；
  4. 同函数未处理 `silhouette:relaxed`、`silhouette:fitted`、`shape:*`、`material:*`，输入「宽松一点」或「换成阔腿裤」会直接把英文原值（`relaxed`、`wide_trousers`）拼进中文胶囊。
- **建议改法**：`sheen` 分支改为 `v === "up" || v === "high" || v.startsWith("+") ? "亮一点" : "低调一点"`；补充 `silhouette`（`relaxed`→宽松、`fitted`→修身）、`shape`（查中文版型名）和 `material` 映射。

#### M-3 · 材质证据表把 `structure = "soft"` 错译为「柔光」
- **位置**：`web/lib/taxonomy.ts:78-90`、`web/components/look/LookCard.tsx:202`
- **现象与复现**：`VALUE_LABEL` 对 `sheen` 与 `structure` 共用同一张键值表，将 `soft` 写死为「柔光」。在结果卡或详情页展开「材质证据」时，针织衫等 `structure.value === "soft"` 的行会显示为 `挺括  柔光`，语义错误。
- **建议改法**：将值翻译改为按属性区分的 `formatAttrValue(attribute, value)`，仅 `sheen:soft` 译为「柔光」，`structure:soft` 译为「柔软」。

#### M-4 · 两处正文/状态色值对比度低于 WCAG AA 4.5:1
- **位置**：`web/app/globals.css:10, 15`
- **现象与复现**：实测对比度如下：
  - `--mute` (`#8f8a83`) 在 `--paper` (`#f3f0ea`) 上为 **3.01:1**，在 `--card` (`#fbfaf7`) 上为 **3.28:1**（用于 10px–12.5px 提示语、时间戳、空状态与步骤等待态）；
  - `--ochre` (`#b07a1e`) 在 `--paper` 上为 **3.27:1**，在 `--card` 上为 **3.56:1**（用于 `CheckBadge`「有条件成立 / 张力」与 `/me`「未解锁」状态文字）。
  均低于 `REVIEW.md` 4.5:1 的可访问性要求。
- **建议改法**：保持纸色暖灰与赭石色相，将 `--mute` 调整为 `#6E6963`（纸底 4.65:1 / 卡底 5.07:1），将 `--ochre` 调整为 `#8C5E10`（纸底 4.82:1 / 卡底 5.25:1）。

#### M-5 · 替换抽屉与单品行的材质证据仅靠 8px 圆点区分，易把「图片推测」误看成「已证实」
- **位置**：`web/components/look/SwapSheet.tsx:76-79`、`web/app/looks/[id]/page.tsx:194-195`（见 [07-look-swap-sheet.png](qa/07-look-swap-sheet.png)）
- **现象与复现**：打开 `/looks/[id]` 或点击任意单品进入替换抽屉，每件单品的成分与光泽前仅有一个 8px 几何圆点（实心/半圆/虚线/空心），页面内没有任何文字图例。在 390px 屏幕上，第 4 个候选「橄榄绿粗齿底德比鞋」的虚线圆（`image_inferred`）极易被肉眼看成实心圆，让用户误把推测成分当成已证实信息。
- **建议改法**：在 `SwapSheet` 副标题下方与 `/looks/[id]` 单品列表顶部增加一行轻量图例（`● 已证实 · ◐ 用户描述 · ◌ 图片推测 · ○ 未知`），或对 `image_inferred` / `unknown` 项直接用 `<EvidenceTag />` 带出文字。

#### M-6 · 4 件套平铺拼图中 `03` 编号被外套下摆遮挡，编号跳号为 `01 / 02 / 04`
- **位置**：`web/components/look/LookCollage.tsx:13-18, 127-141`（见 [05-create-results.png](qa/05-create-results.png)、[09-create-interview.png](qa/09-create-interview.png)、[12-today.png](qa/12-today.png)）
- **现象与复现**：打开任意带外套的 4 件套卡片（`/create` 结果、`/` 今日、`/looks/[id]`），`bottom` 位于 `x:26, y:52, z:1`，其左上角 `03` 角标恰好落在 `outer`（`x:0..60, y:2..62, z:3`）衣摆之下，被完全盖住，视觉上只看得到 `01`、`02`、`04`。
- **建议改法**：为 `bottom` 槽位的编号角标单独定位（例如置于 `bottom-[6%] left-[6%]` 或 `top-[18%] left-[6%]` 避开外套叠加区域），确保 4 个序号完整可见。

#### M-7 · 「计划穿 / 穿过了」取消点击仅改本地状态、不同步后端
- **位置**：`web/components/look/SaveBar.tsx:25-29`
- **现象与复现**：在 `/looks/[id]` 点亮「计划穿」，再点击一次使其变回未选中态，随后前往 `/me` →「已保存 → 计划穿」，该套搭配仍然保留在列表中，刷新后状态回弹。原因是 `SaveBar` 对非 `favorite` 状态取消时直接 `return`，未通知后端。
- **建议改法**：若首版不提供 `unplan`/`unworn` 接口，点击已选中的「已计划/已穿过」时应提示「已记录，可在「我的」查看」而非假装取消；或在 SPEC §4 补齐取消接口并同步调用。

---

### 建议（Nit）— 8 条

1. **[N-1] 结果页点「换上」后已展开的详情折叠**（`web/components/create/RunView.tsx:193`，见 [06-create-details-swap.png](qa/06-create-details-swap.png)）：外层 `motion.div` 使用 `key={look.id}`，换上生成新版本 `id` 后卸载了 `<LookCard>` 导致 `open` 复位。建议改为 `key={look.tier}`，保持展开状态。
2. **[N-2] 预置参考图横滑卡选中黑框顶部被裁切，且标题前缀过长截掉核心信息**（`web/components/create/CreateForm.tsx:214, 232-239`、`server/app/data/references.json`，见 [03-create-ref.png](qa/03-create-ref.png)）：容器缺上内边距致 `ring-2 ring-offset-2` 顶部被削平（建议改 `py-1.5`）；且 `北欧通勤品牌风格 · 炭灰长线条` 在 132px 宽度下被截成 `北欧通勤品牌风格...`，与上方 `品牌风格` 标签重复，建议卡片优先展示 `·` 后的短标题（如「炭灰长线条」「材质实验」）。
3. **[N-3] 72h 热榜在冷启动演示环境下几乎全显示 0**（`server/app/api/discovery.py:133-156`，见 [14-explore-hot.png](qa/14-explore-hot.png)）：新库中除当次互动外其余条目均显示 `收藏 0  跟穿 0  有据点评 0`，建议在 Demo 种子库预置一批有梯度的 72h 示例计数，或全 0 时改展示编辑点评摘要。

   ✅ 已修复（Codex） 72h 热榜预置八档基础计数，并叠加窗口内的真实收藏、跟穿和有据点评。

4. **[N-4] 风格占比色块 ≤ 20% 时文字截断且手柄紧压数字**（`web/components/style/StyleMixer.tsx:96-126`，见 [02-mix.png](qa/02-mix.png)）：如 18% 时显示 `先锋浪...` 且白色拖拽胶囊紧贴数字边缘。建议单项 `< 22%` 时将数字缩至 `text-[22px]` 并居中对齐、左右留出 `px-3`。
5. **[N-5] 今日推荐眉标折行出现单字孤儿「节」**（`web/app/page.tsx:96-101`，见 [12-today.png](qa/12-today.png)）：套用风格名片后 `今日推荐 · 通勤 · 按「冷调极简 · 旧色细节」` 折成两行掉出一个 `节」`。建议眉标加 `min-w-0 flex-1 truncate` 或将名片来源移到标题下方。
6. **[N-6] 面试场景「稳妥」与「个性」出现相同标题**（`server/app/engine/explain.py:146-154`，见 [09-create-interview.png](qa/09-create-interview.png)）：`title_item()` 只要存在外套就固定取外套命名，导致两套均叫 `藏青面试 · 长大衣`。建议当套内 `core` 非外套（或同批次外套装撞车）时，优先用 `core` 的颜色与品类命名（如「牛血红面试 · 长筒靴」）。

   ✅ 已修复（Codex） 标题按核心单品的颜色与品类命名，同批重名时加档位区分，并已覆盖共用外套的面试场景。

7. **[N-7] Toast 遮挡吸顶 Tab 栏 + 修改输入框聚焦出现双层描边**（`web/components/ui/Toast.tsx:26`、`web/components/look/ModifyBar.tsx:104`，见 [06-create-details-swap.png](qa/06-create-details-swap.png)、[08-look-modify.png](qa/08-look-modify.png)）：Toast 顶置 `top: 14px` 会盖住结果页三档切换栏，建议移至 TabBar 上方或顶部留白区；`ModifyBar` 输入框建议加 `focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ink` 消除双黑框。
8. **[N-8] 细碎文案、缩略图锁标与组件拆分**：
   - **事实笔误**：`server/app/data/breakdowns.json:11` 中 `breakdown_01`（粗针开衫 + 缎面长裙）的天气说明写了「由室外进入暖厅时可脱**西装**」，应改为「可脱开衫」。
   - **去掉内部术语**：`web/app/onboarding/page.tsx:68`「No.00 — **冷启动** · 30 秒」建议改为「No.00 — 风格底色 · 30 秒」；`web/app/explore/page.tsx:58`「按**曝光校正后的有效收藏**」建议改为「按近 72 小时的收藏、跟穿和有依据的点评排序」。
   - **缩略图锁标过重**：`web/app/me/page.tsx:207` 的 3 列已保存小图上 `<LookCollage>` 仍渲染锁定角标（见 [16-me.png](qa/16-me.png)），建议加 `showLock={false}` 隐藏。
   - **社区资格闭环提示**：`/me` 列出「结构化试评 0/1」，但 S0 前端尚无带 `note` 提交试评的入口，建议在「接下来」提示中写明「试评入口将在 S1 开放」。
   - **超 250 行组件**（`REVIEW.md` 建议）：`web/components/create/CreateForm.tsx`（406 行，可拆出 `MixSheet`）、`web/app/looks/[id]/page.tsx`（263 行）、`web/app/me/page.tsx`（263 行）。

   ✅ 已修复（Codex） 后端拆解已改为「可脱开衫」，并逐图核对四篇文案，校正领口、裤脚和配色等描述。

---

## 四、审美与文案评审

### 整体观感：有品味、无明显 AI 味
- **做得非常好的地方**：
  1. **材质与排版克制**：暖纸色 `#F3F0EA` 配合 4.5% SVG 纸纹噪点、Instrument Serif 斜体英文与 Noto Serif SC 中文标题、JetBrains Mono 编号与配方，像一本小型独立时装刊物，没有泛滥的渐变卡片、毛玻璃炫光或「AI 魔法星星」堆砌。
  2. **风格名片（[11-muse-card.png](qa/11-muse-card.png)）与秀场拆解（[15-explore-breakdown.png](qa/15-explore-breakdown.png)）是最高光的两屏**：黑底卡片右侧把色板做成布料织边（selvedge），留白与比例极佳；拆解页 4:5 实拍质感参考图紧接 5 色条与 5 维度编辑注记，完全像专业穿搭杂志的编辑专题。
  3. **SVG 平铺单品库与编辑文案扎实**：36 版型 × 13 材质辨识度高（罗纹、双面呢、斜纹、德比鞋鞋带都能一眼看清）；替换理由、材质关系和检查提示全部落到具体单品、光泽、松量与步态，零禁用词、零空泛夸赞。

### 可以再往上提一档的具体微调
1. **结果卡信息呼吸感**（[05-create-results.png](qa/05-create-results.png)）：卡片内「标题 → 目标风格 → 占比条 → 灰色公式胶囊 → 核心单品 → M1/M2」目前垂直节奏略密（`mt-1` / `mt-3` / `mt-4` 堆在一起）。建议把标题与公式区域拉开：标题下 `mt-1.5` 放目标风格行，公式胶囊上方增至 `mt-4`、内部上下留白 `py-3`，并在「核心单品」上方加一条 `border-t border-hair pt-4`，视觉分层会立刻清爽很多。
2. **调整页底部双层固定栏占屏比**（[08-look-modify.png](qa/08-look-modify.png)）：`/looks/[id]` 属于沉浸式二级编辑页，底部同时常驻 `TabBar`（68px）+ `ModifyBar`（约 110px），共占去 844px 屏幕的 21%，让单品列表可视区偏矮。建议把 `/looks/` 加入 `AppShell` 的 `HIDE_TABS`，只保留返回键 + 底部 `ModifyBar`，能立刻多出 68px 呼吸空间，整体更像原生编辑工具。
3. **预置参考图卡片信息密度**（[03-create-ref.png](qa/03-create-ref.png)）：底部文字区背景 `#FBFAF7` 很干净，但 132px 宽配合 12.5px 单行标题显得局促；将卡片宽微调至 `144px` 并只显示核心短标题（8 字以内），再把 `caption` 保持在下方展示，精致度会明显提升。

---

## 五、审阅结论（对照 `REVIEW.md` 逐项核查）

| 类别 | 检查项 | 核查方法 | 结论 |
| --- | --- | --- | --- |
| **阻断** | 无密钥 / `.env` / 非自有版权图片 / 真人面孔 / 品牌 logo | `find` + `.gitignore` + 复核 `web/public/refs/ref_01..08.jpg` | **通过**（仅 `.env.example`；`server/var/` 已 gitignore） |
| **阻断** | 接口字段与 `docs/SPEC.md` 一致（命名、类型、SSE 顺序） | 比对 `/openapi.json` 24 路由 / 27 操作、`models.py`、`types.ts`、SSE 实测 | **通过**（`parsed`→`formula`×3→`look`×3→`done`，snake_case 一致） |
| **阻断** | 无外部 Key 主路径全通 | 浏览器 7 步走查 + 57 项 `pytest` | **通过** |
| **阻断** | 硬约束未违反且不误标 `compatible` | API 实测面试（avg ≥ 4、denim 标 tension）、雨天（0 suede）、禁黑、锁定外套 | **通过** |
| **阻断** | 三套 tier 与核心单品不重复 | 参考图 + 面试场景实测 + 单测 | **通过** |
| **阻断** | 390px 无横向滚动/溢出/遮挡 | 全 17 屏 `scrollWidth === 390` 检测 + 逐图目视检查 | **通过**（仅 `03` 角标被外套盖住，列为 M-6） |
| **阻断** | 输入校验与文件上传安全（≤ 8MB、类型白名单、无 SQL 拼接） | 审 `references.py`、`parse.py`、`db.py` + `415` 实测 | **通过**（ORM 参数化查询，上传限流 8MB + MIME + Pillow verify + 像素上限 24MP） |
| **重要** | 材质属性含 evidence 且不误示推测为已证实 | 核查 114 件单品 684 项材质全带 evidence；审 `SwapSheet`/`looks/[id]` | **待改进（M-3、M-5）** |
| **重要** | 每张方案卡 4 要素齐全（目标风格、核心单品、2 条材质关系、1 条替换建议） | 审 `LookCard.tsx` + 实测截图 `05`/`06` | **通过** |
| **重要** | 替换/修改后重检整套并高亮 diff | 实测 `07`/`08` + `looks.py` | **通过**（仅 `ModifyBar` 文案映射有误，见 M-2） |
| **重要** | 偏好记忆 scope 正确 | 实测 `/` 与 `/me` 4 条用例 | **待改进（M-1）** |
| **重要** | 加载/空/错误三态及断网不白屏 | 审 `error.tsx`、`ErrorState`、skeleton 与空态组件 | **通过** |
| **重要** | 动效尊重 `prefers-reduced-motion` | 核查 `globals.css:196` + `AppShell.tsx:27` `<MotionConfig reducedMotion="user">` | **通过** |
| **重要** | 可访问性（可读名、对比度 ≥ 4.5:1、触控 ≥ 40px） | WCAG 对比度脚本 + ARIA 核查 | **待改进（M-4 对比度）** |
| **文案** | 禁用词 / emoji 堆砌 / 空泛解释 / 虚构明星品牌点评 | 全仓 `grep` + Python Unicode emoji 扫描 + 抽查 JSON 文案 | **通过**（全仓 0 禁用词、0 emoji、0 真实品牌/明星名；仅 1 处笔误见 N-8） |

**终审建议**：**有条件通过（Conditional Pass）**——当前无 Blocker，核心主路径与视觉完成度很高；建议在合并/对外演示前由 Claude 与 Codex 优先闭环 **M-1、M-2、M-3、M-4、M-5、M-6** 六项（预计总改动量 < 150 行），其余建议项按排期随 T4.1 收口。

---

## 六、前端修复记录（Claude）

| 编号 | 处理 |
| --- | --- |
| M-2 | 理解胶囊按 `sheen:up/down`、`silhouette`、`shape`、`material` 映射中文，不再透出英文枚举 |
| M-3 | 新增 `formatAttrValue(attribute, value)`，`structure:soft` 显示「柔软」 |
| M-4 | `--mute` → `#6E6963`，`--ochre` → `#8C5E10`，纸底与卡底均 ≥ 4.5:1 |
| M-5 | 替换抽屉与单品列表顶部加证据图例 |
| M-6 | 拼图编号移到最上层覆盖层，按布局选择不被遮挡的角落 |
| M-7 | 已计划 / 已穿过再次点击改为提示查看位置，不再假装取消 |
| N-1 | 结果卡按档位做 key，「换上」后详情保持展开 |
| N-2 | 参考图横滑留出选中描边空间，卡片 144px，只显示短标题 |
| N-4 | 占比 < 22% 的色块数字缩小，< 14% 隐藏标签 |
| N-5 | 今日眉标单行截断 |
| N-7 | Toast 移到底部操作栏上方；修改输入框只保留一层描边 |
| N-8 | 去掉「冷启动」「曝光校正」等内部术语；缩略图不显示锁标；资格页说明试评入口 S1 开放；`MixSheet` 拆出独立组件 |
| 审美 1–3 | 结果卡加大节奏与分隔；调整页隐藏底部 Tab，只留修改栏；参考图卡加宽 |

