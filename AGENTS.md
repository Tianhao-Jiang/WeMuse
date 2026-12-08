# AGENTS.md — WeMuse

所有 Agent（Claude Code / Codex / Antigravity）先读这份，再读自己的专属文件与 `docs/SPEC.md`。

## 项目是什么

WeMuse：AI 穿搭复刻与风格名片。用户从一张参考图或一个场景出发，拿到「稳妥 · 个性 · 突破」
三套能解释、能替换的搭配。首版是免登录移动 H5 Demo（S0 原型），不做衣橱全量上传、不做配饰。

- 产品与接口契约：`docs/SPEC.md`（唯一事实来源，改接口先改它）
- 任务看板：`docs/TASKS.md`（交接状态只写在这里，不靠人肉复制粘贴）
- 审查红线：`REVIEW.md`

## 仓库结构

```
WeMuse/
├── AGENTS.md  CLAUDE.md  GEMINI.md  REVIEW.md  README.md
├── docs/      SPEC.md  TASKS.md  METRICS.md  QA.md
├── web/       Next.js 15 App Router 移动 H5（Claude 负责）
│   ├── app/          路由：/ (Today) /create /looks/[id] /muse /explore /me
│   ├── components/   UI 组件；components/garments/ 为 SVG 平铺单品库
│   └── lib/          api.ts（类型化客户端）、types.ts（照抄 SPEC）、store.ts（zustand）
├── server/    FastAPI 模块化单体（Codex 负责）
│   ├── app/main.py   app/api/  app/engine/  app/data/*.json  app/db.py
│   └── tests/        pytest
└── dev.sh     一键启动前后端
```

## 技术栈

- 前端：Next.js 15 · React 19 · TypeScript strict · Tailwind CSS v4 · framer-motion · zustand
- 后端：Python 3.12 · FastAPI · Pydantic v2 · SQLAlchemy 2 + SQLite（`DATABASE_URL` 可切 Postgres）· Pillow
- 引擎：规则 + 授权案例排序为默认；LLM 仅为可选适配器（`WEMUSE_LLM`），无 key 必须能完整跑

## 运行与测试

```bash
./dev.sh                                   # 同时起 server:8000 与 web:3000
cd server && python -m venv .venv && .venv/bin/pip install -r requirements.txt
cd server && .venv/bin/uvicorn app.main:app --reload --port 8000
cd server && .venv/bin/pytest -q           # 后端测试，必须全绿
cd web && npm install && npm run dev       # http://localhost:3000
cd web && npm run build && npm run lint    # 前端构建与 lint，必须通过
```

## 分工与文件所有权（不要改别人负责的文件，需要改就在 TASKS.md 留言）

| Agent | 负责 | 拥有的路径 |
| --- | --- | --- |
| Claude Code | 架构、任务分发、UI/交互设计、前端实现、集成 | `web/**`（除 garments）、`AGENTS.md` `CLAUDE.md` `REVIEW.md` `docs/SPEC.md` `docs/TASKS.md` `dev.sh` |
| Codex | 后端、推荐引擎、种子数据、较重的代码（SVG 单品库） | `server/**`、`web/components/garments/**` |
| Antigravity | 审阅、文档、多模态、浏览器验收 | `README.md` `GEMINI.md` `docs/METRICS.md` `docs/QA.md` `web/public/refs/**` |

## 硬红线

1. **不提交密钥**：`.env*`、token、cookie、二维码一律不进仓库。只提供 `.env.example`。
2. **素材只用自有版权**：示例图只用自绘 SVG 或自生成的图，且无真人可识别面孔、无 logo；真人照片、品牌 logo 不进仓库。
3. **不写真实明星/品牌的虚构点评**。「学明星」用「演唱会舞台风格」这类泛称，品牌拆解用风格维度描述。
4. **接口契约以 SPEC 为准**：字段名 snake_case；新增字段先写进 SPEC。
5. **不做的事**：配饰、衣橱全量上传、登录注册、支付。
6. **无外部 key 也能跑通全流程**。任何 LLM 调用都要有规则兜底与超时。
7. **文案**：像时装编辑写的中文，具体、克制。禁用「赋能/打造/完美/绝绝子/yyds」和 emoji 堆砌。
8. **只有 Claude 执行 git commit / push**，其他 Agent 改完在 TASKS.md 勾选并写一句交接说明。

## 代码风格

- TS：函数组件 + hooks；组件文件 PascalCase；不写 `any`；样式用 Tailwind + `app/globals.css` 里的设计 token。
- Python：类型注解齐全；Pydantic 模型与 SPEC 同名；引擎纯函数化便于测试；用 `ruff` 风格（行宽 100）。
- 注释只写「为什么」，不写「做了什么」。

## 设计 token（前端，Claude 维护）

纸色 `#F3F0EA` · 墨色 `#141414` · 石墨 `#5E5A55` · 发丝线 `rgba(20,20,20,.12)` ·
漆红（突破/强调）`#A3261B` · 橄榄（个性）`#5B5E3A` · 赭石（条件张力）`#B07A1E`。
字体：Instrument Serif（拉丁标题）· Noto Serif SC（中文标题）· Inter / PingFang（正文）· JetBrains Mono（元数据）。
