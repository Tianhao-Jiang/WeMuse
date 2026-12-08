# WeMuse

*From one reference or one occasion, get three looks you can understand, adjust, and actually wear.*

<p align="center">
  <img src="docs/media/hero.jpg" alt="WeMuse 三屏界面预览：风格占比滑杆、三套流式结果、锁定与自然语言微调" width="100%" />
</p>

---

## 写给第一批打开这个仓库的朋友

如果你平时不怎么研究穿搭，但偶尔站在衣柜前，或者刷了半小时收藏夹，还是不知道明天出门该怎么穿——WeMuse 就是为你做的。

我们见过太多相似的挫败感：看到一张很好看的街拍或演出造型，照着买了一件同色外套，穿在自己身上却总觉得不对；打开市面上的穿搭工具，还没看到任何建议，先被要求填二十道风格问卷，或者把整个衣柜几十件衣服一件件拍照抠图上传。很多人就在第一步关掉了页面。

做这件事时，我们达成了一个很直接的共识：**普通人需要的不是「替代自己做决定的黑盒」，也不是另一套繁重的衣橱录入作业，而是一位懂行、说话实在的朋友。**

它应该做到三件事：

1. **零门槛起步**：免登录打开就能用，不弹问卷，也不要求先上传全量衣橱。拿一张让你心动的参考图，或者选一个即将要去的场合，滑动一下风格占比，立刻进入搭配。
2. **讲清为什么，而不是只给一句「很好看」**：每一套方案都明确列出核心单品、两条材质关系、一个可立刻执行的替换建议，以及整套在温度、场合、叠穿松量上的检查结果。看不出面料成分的地方，老老实实标成「图片推测」或「未知」，绝不假装看懂。
3. **帮你把审美慢慢留下来**：从「不知道怎么穿」到「知道自己为什么这么穿」，把一次次调整、喜欢和拒绝，沉淀成你自己的风格名片和偏好记忆。

当前仓库是 WeMuse 的 **S0 原型（免登录移动 H5 Demo）**，聚焦核心体验验证，暂不做全量衣橱上传、配饰、登录注册与支付。

---

## 5 分钟体验

免登录、无需任何 API Key，跑起 `./dev.sh` 打开 `http://localhost:3000`（建议浏览器切到 `390×844` 手机视口）即可按顺序走完「风格占比 → 参考图/场景生成 → 锁定与一句话改稿 → 风格名片 → 今日限制 → 探索拆解 → 偏好记忆」完整主路径。详细图文步骤与常见问题请看 **[`docs/GUIDE.md`](docs/GUIDE.md)**。

| 冷启动占比 → 流式生成 → 切三套方案 | 锁定外套 → 一句话改鞋 → 红圈 Diff 高亮 |
| :---: | :---: |
| <img src="docs/media/demo-create.gif" width="260" alt="冷启动调节风格占比并流式生成三套搭配" /> | <img src="docs/media/demo-modify.gif" width="260" alt="锁定外套并用自然语言改鞋的微调演示" /> |

---

## 它怎么帮你做决定

| 模块 | 解决什么问题 | Demo 里可以怎么体验 |
| --- | --- | --- |
| **为我复刻 · Create** | 看到喜欢的图或确定了场合，不知道怎么转译到自己身上 | 首次可经 30 秒滑杆设定风格占比（`/onboarding`）；上传参考图（或选 8 张预置参考图 / 8 个穿衣场景）→ 选天气 → 流式先出搭配公式、再补自绘 SVG 单品平铺图，一次给到**稳妥 · 个性 · 突破**三套差异方案。支持锁定单品、单位置换预检、以及自然语言修改（如「保留外套，换成适合通勤的鞋」），每次改动自动重检整套、记录版本链并支持撤销 |
| **风格名片 · Muse** | 说不清自己到底喜欢什么风格 | 不填问卷，通过 10 张平铺示例图左滑（不喜欢）/ 右滑（喜欢）/ 上滑（想尝试），结合风格占比，生成可编辑关键词、可导出 PNG 的黑底风格名片，并一键按名片生成三套搭配 |
| **今天穿什么 · Today** | 每天出门前选择困难 | 结合天气温度（Demo 默认 12 月北京晴 2°C）、通勤场合提示、风格名片与偏好记忆给出今日一套，可换一套，也可以直接说「今天不想穿黑色」（当日生效、次日 0 点过期）或去「我的」设为长期约束 |
| **探索 · Explore** | 想系统看懂风格，而不只是盲目收藏 | 围绕「都市极简」「先锋浪漫·材质实验」两个常青系列，按版本化审美公约（Style Charter）呈现编辑周选（每系列每周 4 套）、72 小时热榜与 4 篇秀场/舞台风格/品牌原型五维度拆解 |
| **我的 · Me** | 查看并纠正系统对自己的理解 | 管理风格名片、已保存造型（收藏 / 计划穿 / 穿过分开记录）、随时启用/停用或纠正偏好记忆作用域，并展示后续社区解锁的 6 项资格进度 |

关于搭配判断的完整维度（材质、天气、颜色、风格、场景、比例、证据状态，以及看到一套秀场穿搭该怎么学），见 [`docs/METRICS.md`](docs/METRICS.md)。

---

## 本地运行 Demo

**无任何外部 API Key 也能完整跑通全流程。** 默认使用本地规则引擎；想接自己的大模型 key，见下方「[接入自己的 API Key（可选）](#接入自己的-api-key可选)」。

### 一键启动（推荐）

```bash
./dev.sh
```

启动后访问：
- 前端移动 H5：`http://localhost:3000`（建议浏览器开 390×844 手机视口体验）
- 后端 FastAPI：`http://localhost:8000`（接口文档 `/docs`，健康检查 `GET /api/health`）

### 分步安装与运行

```bash
# 1. 后端（Python 3.12 + FastAPI + SQLite）
cd server
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --port 8000

# 后端测试
cd server && .venv/bin/pytest -q

# 2. 前端（Next.js 15 + React 19 + Tailwind CSS v4）
cd web
npm install
npm run dev

# 前端构建与静态检查
cd web && npm run build && npm run lint
```

### 接入自己的 API Key（可选）

不配任何 key，全部功能照常可用。想让大模型参与进来，按下面三步：

1. 复制配置文件（`server/.env` 已被 `.gitignore` 忽略，不会被提交）：

   ```bash
   cp server/.env.example server/.env
   ```

2. 在 `server/.env` 里选一种写法：

   | 服务 | 需要填的变量 |
   | --- | --- |
   | OpenAI | `WEMUSE_LLM=openai`<br>`OPENAI_API_KEY=你的 key`<br>`WEMUSE_OPENAI_MODEL=你账号可用的型号` |
   | Google Gemini | `WEMUSE_LLM=gemini`<br>`GEMINI_API_KEY=你的 key`<br>`WEMUSE_GEMINI_MODEL=你账号可用的型号` |
   | 兼容 OpenAI 接口的服务（通义千问、DeepSeek、豆包等） | `WEMUSE_LLM=openai`<br>`OPENAI_API_KEY=该服务的 key`<br>`WEMUSE_OPENAI_BASE_URL=该服务的兼容地址`<br>`WEMUSE_OPENAI_MODEL=该服务的型号` |

   兼容地址常见写法：通义千问 `https://dashscope.aliyuncs.com/compatible-mode/v1`，DeepSeek `https://api.deepseek.com/v1`，火山方舟 `https://ark.cn-beijing.volces.com/api/v3`。以各家文档为准。代码里的默认型号只是占位，建议明确写上你要用的型号。

3. 重启 `./dev.sh`，然后确认生效：

   ```bash
   curl -s localhost:8000/api/health
   ```

   返回里 `"engine": "llm"` 就是接上了。

**接上之后多了什么。** 坦白说，目前不多：每次生成三套方案时，规则引擎会给每套准备 3 个候选标题，由模型挑出读起来最自然的一个。只有这一处用到模型。单品选择、天气和场合硬约束、整套检查、材质证据、替换和改稿，结果都和不配 key 时一样。这是有意的：规则负责「不能出错」的部分，模型先只碰「说得好不好听」的部分。

**发出去的是什么。** 只发搭配公式和候选标题，这些都是单品库里的文字。不发图片，不发你上传的照片，不发你输入的话，也不发会话 ID。每次生成只请求一次，超时 8 秒。超时、报错或返回格式不对，都会自动改用规则标题，页面不会报错。生成接口返回的 `model.engine` 为 `llm` 时，说明这一批标题是模型挑的。

**注意。** 服务需要支持 JSON 输出（OpenAI 兼容接口里的 `response_format: json_object`）。不支持的话，每次都会退回规则标题，不影响使用。key 只放在 `server/.env`，不要写进前端代码。

---

## 仓库结构

```text
WeMuse/
├── AGENTS.md           # 全体协作总纲、红线与设计 token
├── CLAUDE.md           # Claude Code 专属职责
├── GEMINI.md           # Antigravity 专属职责
├── REVIEW.md           # 终审红线清单（Blocker / Major / Copy / Nit）
├── README.md           # 项目说明（本文件）
├── LICENSE             # MIT
├── dev.sh              # 一键启动前后端
├── docs/
│   ├── GUIDE.md        # 5 分钟完整图文使用教程与常见问题
│   ├── SPEC.md         # 产品与接口契约（唯一事实来源）
│   ├── TASKS.md        # 任务看板与交接日志
│   ├── METRICS.md      # 用户视角的穿搭指标体系
│   ├── QA.md           # 浏览器验收与审阅记录
│   ├── guide/          # 最新完整体验路线截图（01–22）
│   ├── media/          # 展示主图与交互动图（hero / demo GIF）
│   └── qa/             # 主路径验收截图存档
├── web/                # Next.js 15 App Router 移动 H5
│   ├── app/            # 路由：/ (Today) /onboarding /create /looks/[id] /muse /explore /me
│   ├── components/     # UI 组件；components/garments/ 为 36 版型 × 13 材质 SVG 平铺单品库
│   ├── lib/            # api.ts、types.ts、store.ts
│   └── public/refs/    # 8 张自生成示例参考图（无真人面孔、无 logo）
└── server/             # FastAPI 模块化单体（114 件单品种子库 + 规则引擎）
    ├── app/            # main.py、api/、engine/、data/*.json、db.py
    └── tests/          # pytest 用例
```

---

## 三家 Agent 如何协作

这个仓库采用多 Agent 并行协作模式，核心原则是**单一契约 + 清晰文件所有权 + 看板交接**：

- **单一契约**：所有接口路径、字段命名（`snake_case`）、词表枚举与引擎行为以 [`docs/SPEC.md`](docs/SPEC.md) 为唯一事实来源，改接口先改 SPEC。
- **看板交接**：任务状态与交接说明统一记录在 [`docs/TASKS.md`](docs/TASKS.md)，不靠口头同步；终审统一对照 [`REVIEW.md`](REVIEW.md) 逐条核对。
- **职责边界**：

| 成员 | 负责范围 | 拥有路径 |
| --- | --- | --- |
| **Claude Code** | 架构设计、任务分发、UI/交互系统、前端页面实现、前后端集成与 Git 发布 | `web/**`（除 `garments`）、`AGENTS.md` `CLAUDE.md` `REVIEW.md` `docs/SPEC.md` `docs/TASKS.md` `dev.sh` |
| **Codex** | 后端服务、推荐引擎（parse / filter / check / rank）、种子数据、单测、SVG 平铺单品库 | `server/**`、`web/components/garments/**` |
| **Antigravity** | 指标体系与项目文档、示例参考图生成与视觉核验、浏览器主路径验收、代码与文案审阅 | `README.md` `GEMINI.md` `docs/METRICS.md` `docs/QA.md` `web/public/refs/**` |

---

## 已知限制

这是一个早期原型，有几件事要先说清楚：

- **上传图片的解析是启发式的**：没有配置模型 key 时，引擎用取色和分区推测单品，所有结论都会标成「图片推测」，不会冒充看懂了面料。
- **大模型目前只参与挑标题**：接了 key 之后，模型只从规则给出的候选标题里挑一个，不参与参考图解析和搭配排序；这条路径用模拟接口测过超时和回落，没在真实服务上长期跑过。
- **单品与案例全是虚构数据**：114 件单品、秀场拆解和 8 张参考图都是为 Demo 自制的，不对应任何真实品牌或真人。
- **默认 SQLite**：`DATABASE_URL` 可以换成 PostgreSQL，但这条路径没实际连过。
- `/dev/garments` 是给开发者核对 SVG 单品图的图鉴页，生产构建里也保留了。

---

## 界面预览

> 以下为 `390×844` 移动视口、纯规则引擎（无外部 API Key）下的最新实机截图。完整 22 张分步教程见 [`docs/GUIDE.md`](docs/GUIDE.md)，早期验收走查记录见 [`docs/QA.md`](docs/QA.md)。

| 冷启动 · 风格占比 | 为我复刻 · 三套方案卡 | 自然语言微调 · Diff |
| :---: | :---: | :---: |
| <img src="docs/guide/02-onboarding-mix.png" width="240" alt="风格占比滑杆" /> | <img src="docs/guide/05-create-results.png" width="240" alt="为我复刻结果卡" /> | <img src="docs/guide/09-look-modify-diff.png" width="240" alt="锁定外套与自然语言改鞋" /> |
| 拖动色块分界，实时读出风格比例 | 平铺拼图、公约版本、公式与核心单品 | 锁定外套 + 理解胶囊 + 红圈高亮 |

| 风格名片 · Muse Card | 今日穿什么 · 即时约束 | 探索 · 秀场五维拆解 |
| :---: | :---: | :---: |
| <img src="docs/guide/14-muse-card.png" width="240" alt="风格名片" /> | <img src="docs/guide/17-today-no-black.png" width="240" alt="今日不想穿黑色" /> | <img src="docs/guide/20-explore-breakdown.png" width="240" alt="秀场五维度拆解" /> |
| 10 张滑卡沉淀可编辑织边名片 | 随口说「今天不想穿黑色」，次日 0 点失效 | 材质 / 颜色 / 风格 / 场景 / 天气拆解 |

---

## License

[MIT](LICENSE)。示例参考图为 AI 生成、无真人面孔与 logo；字体通过 Fontsource 引入，遵循各自的 SIL Open Font License。
