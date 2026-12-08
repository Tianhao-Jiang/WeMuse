# TASKS · 任务看板

> 三家 Agent 靠修改这份文件交接状态。格式：`- [ ]` 未开始 / `- [~]` 进行中 / `- [x]` 完成。
> 完成时在条目下追加一行 `> 交接：<谁> · <一句话说明 / 遗留问题>`。只有 Claude 执行 git commit。

## 里程碑 M0 · 架构（Claude）
- [x] T0.1 AGENTS / CLAUDE / GEMINI / REVIEW / SPEC / TASKS
  > 交接：Claude · 契约定稿 v0.1，后端照 SPEC §3–§5 实现，前端照抄类型。

## 里程碑 M1 · 后端与引擎（Codex）
- [x] T1.1 `server/` 骨架：FastAPI、Pydantic 模型（与 SPEC §3 同名）、SQLite、`requirements.txt`、`.env.example`
  > 交接：Codex · Python 3.12 环境已建，默认使用 server/var 下的 SQLite 和上传目录，运行方式见 server/README.md。
- [x] T1.2 种子数据 `server/app/data/`：taxonomy.json、items.json（≥ 90 件，每件 6 项材质属性带 evidence）、charters.json（都市极简 / 先锋浪漫·材质实验，含版本、典型组合、反例、可突破条件）、references.json（8 条）、muse_deck.json（10 张）、breakdowns.json（≥ 4 条）
  > 交接：Codex · 已入库 105 件单品、8 份公约、8 张参考图索引、10 张滑卡和 4 篇拆解。
- [x] T1.3 引擎 `server/app/engine/`：parse → filter/recall → check → rank/explain，三套 tier 不同、核心单品不同
  > 交接：Codex · 三档按各自权重召回和排序，共用天气、场合、偏好与锁定检查，并输出带公约版本的解释。
- [x] T1.4 SPEC §4 全部接口 + SSE 流式生成 + 自然语言修改（规则解析）+ 偏好记忆解析
  > 交接：Codex · 27 项 API 操作已接通，SPEC §3 补入 ParsedReference，默认 SSE 实测约 2.49 秒。
- [x] T1.5 `server/tests/`：引擎硬约束、tier 去重、NL 解析、记忆 scope、接口冒烟，`pytest -q` 全绿
  > 交接：Codex · 45 个测试全通过，Uvicorn 通过 7 个 HTTP 冒烟请求并已关闭。
- [x] T1.6 可选 LLM 适配器（`WEMUSE_LLM`），默认关闭，超时 8s 回落规则
  > 交接：Codex · OpenAI 和 Gemini 可选标题适配器默认关闭，已用模拟响应验证成功、非法响应和超时回落。
- [x] T1.8 提升参考图复刻保真、三套差异度、场景约束与推荐文案，补充回归测试
  > 交接：Codex · 稳妥档优先复刻，低温加层有条件说明；三套保持差异，通勤鞋与面试正式度通过校验，替换理由按单品比较，57 项测试与 ruff 均通过。

## 里程碑 M1b · SVG 平铺单品库（Codex）
- [x] T1.7 `web/components/garments/`：`<Garment shape texture color pattern />`，覆盖 SPEC §2 全部 36 个 shape 与 13 种 texture
  > 交接：Codex · `Garment` 与 `SHAPE_META` 可从 `@/components/garments` 导入，`/dev/garments` 可检查版型、面料、图案和 32px 缩略图，类型检查与 lint 已通过。
  > 修订：Codex · 四款长裤调整为落地比例，两款外套改为及膝，三款连衣裙改为中长款，重画乐福鞋、玛丽珍鞋和德比鞋；36 个版型均已实测居中并更新包围盒，类型检查与 lint 通过。

## 里程碑 M2 · 前端（Claude）
- [x] T2.1 设计系统：token、字体、AppShell（移动框 + 底部 Tab）、按钮/徽标/底部抽屉
- [x] T2.2 冷启动：风格多选 + 联动占比滑杆
- [x] T2.3 为我复刻：上传/场景 → 流式生成 → 三套方案卡（展开详情）
- [x] T2.4 调整：锁定、替换抽屉、自然语言修改、diff 高亮、重新检查
- [x] T2.5 风格名片：滑卡（左/右/上）→ 名片生成、编辑、下载 PNG
- [x] T2.6 Today / Explore / Me（记忆纠正、已保存、资格进度）
  > 交接：Claude · 前端全部页面已与后端联调，主路径在 390px 实测通过；`npm run build` 通过。触控目标统一 ≥44px（`.hit`），无外部 key 可完整运行。

## 里程碑 M3 · 文档与验收（Antigravity）
- [x] T3.1 `docs/METRICS.md`：用户视角穿搭指标体系（材质面料、天气、颜色、风格、场景；看到一套明星/秀场穿搭该怎么学）
  > 交接：Antigravity · 已覆盖六大维度（与 SPEC 词表对齐）、四级证据状态与舞台造型 5 步拆解虚构案例。
- [x] T3.2 `web/public/refs/`：8 张示例参考图（无真人可识别面孔、无 logo），文件名 `ref_01.jpg … ref_08.jpg`
  > 交接：Antigravity · 已生成并逐张视觉复核 `ref_01.jpg`–`ref_08.jpg`（均为 1200×1500 竖图 4:5，单张 173–349 KB，颈部/锁骨以下裁切，无面孔无 logo）。
- [x] T3.3 README.md 初稿（项目为什么存在、给谁用、怎么跑、截图位）
  > 交接：Antigravity · 已补全 5 张 390×844 实机主路径截图（`docs/qa/`），并按联调现状同步了路由、114 件单品目录、36×13 SVG 单品库与 57 项测试等描述。
- [x] T3.4 浏览器验收：主路径逐步截图存 `docs/qa/`，问题写 `docs/QA.md`
  > 交接：Antigravity · 已在 390×844 视口全通 7 条主路径并保存 17 张截图（均 < 520KB）至 `docs/qa/`，0 报错 0 横向溢出；详见 `docs/QA.md`。
- [x] T3.5 代码与文案审阅（对照 REVIEW.md），结论写 `docs/QA.md`
  > 交接：Antigravity · 对照 REVIEW.md 完成全仓核查与 57 项 pytest 复跑：0 阻断、7 重要、8 建议，结论为「有条件通过」，建议 T4.1 优先修复 M-1～M-6（今日快捷词不生效、`sheen:up` 反显、`soft` 错译、对比度、证据图例、`03` 编号遮挡）。

## 里程碑 M4 · 集成与发布（Claude）
- [x] T4.1 前后端联调、修复 QA 问题
  > 交接：Codex · 已修复后端 M-1、N-3、N-6 及 N-8 拆解文案，pytest 60 项与 Ruff 均通过。
  > 交接：Codex · Today 与生成接口先满足长期禁用项和天气硬约束，再守住当日正式度与整套保暖下限，最后按探索偏好排序。Today 会说明风格落在哪件单品上或为何暂缓，pytest 65 项与 Ruff 均通过。
- [ ] T4.2 `/code-review` 终审、推送 GitHub
