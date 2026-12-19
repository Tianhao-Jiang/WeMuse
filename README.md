# WeMuse v2

从两套穿法开始，慢慢看懂自己为什么喜欢一件衣服。

打开首页，选一套你更喜欢的造型。沿着外套下摆看比例，比较深浅和质感，再用衣柜里现有的衣服试一次。也可以直接选场合，或者拍下衣服学搭配、找相似款。

<p align="center">
  <img src="docs/guide/v2/discover.png" width="30%" alt="在短夹克和长大衣之间比较比例" />
  <img src="docs/guide/v2/compare.png" width="30%" alt="观察衣摆和裤线，再试一遍" />
  <img src="docs/guide/v2/styling.png" width="30%" alt="围绕一件大衣比较两种搭配" />
</p>

[使用指南](docs/GUIDE.md) · [穿搭观察方法](docs/METRICS.md) · [接口说明](docs/SPEC.md) · [本地配置](server/README.md) · [MIT](LICENSE)

## 五分钟试穿

| 想做什么 | 从哪里开始 |
| --- | --- |
| 学看穿搭 | 首页有比例、配色、质感和层次四组对照。点击喜欢的图，看一次具体的观察练习。 |
| 把参考图穿出自己的感觉 | 点「照着搭三套」，比较稳妥、个性和突破三种选择。练习固定关键单品，暂不计天气。 |
| 今天要出门 | 点「按场合搭」，从八种场合中选一个，再设天气和风格偏好。支持锁定、替换、文字调整和收藏。 |
| 已经有一件衣服 | 点「拍照学搭配」，框住单品，确认词条，看看换一双鞋或一件下装会发生什么变化。 |
| 找一件类似的衣服 | 点「拍照找款」，修改款式、颜色和细节。可以复制搜词或带词去平台搜。可选接口配置见下文。 |
| 想多了解一点 | 在「问搭」试试「巴恩风怎么穿」，或去「品牌」比较示例档案。在「我的」回看笔记和收藏。 |

**这是免登录的移动网页演示。** [示例资料](server/app/data/demo)包含 8 个虚构品牌、6 套造型、3 位虚构人物和 3 个主题。出处指向可核对的示例条目。示例价位用于演示筛选，与商家实时价格分开展示。

## 本地运行

建议使用 Python 3.12、Node.js 22 和 npm。在 macOS 或 Linux 的仓库根目录执行以下命令。

```bash
PYTHON=python3.12 ./dev.sh
```

首次运行需要下载依赖。启动后访问 [WeMuse](http://localhost:3000) 或 [API 文档](http://127.0.0.1:8000/docs)。推荐以 390 × 844 视口体验。Windows 可在两个终端中分别启动服务，Python 虚拟环境的可执行文件位于 `.venv\Scripts`。

<details>
<summary>分开启动前后端</summary>

后端在仓库根目录运行以下命令。

```bash
cd server
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8000
```

前端在另一个终端从仓库根目录运行以下命令。

```bash
cd web
npm ci
npm run dev
```

</details>

## 接入自己的 API Key（可选）

默认不需要密钥。无视觉模型时，自己的照片先提取颜色，由你选款式。默认大衣示例保留原框时有标明的预设词条。需要自动分类可安装[离线组件](server/README.md)。没有搜索接口时仍可复制搜词或跳转到平台。

按需将 [server/.env.example](server/.env.example) 复制为 `server/.env`，仅在本机填写所需变量，重启 `./dev.sh`。不要把密钥放进前端或提交到仓库。

| 功能 | 设置 |
| --- | --- |
| 辅助问搭与搭配标题 | `WEMUSE_LLM=openai` 和 `OPENAI_API_KEY`，兼容服务可设 `WEMUSE_OPENAI_BASE_URL` 与 `WEMUSE_OPENAI_MODEL`。也可选 `WEMUSE_LLM=gemini` 和 `GEMINI_API_KEY`。 |
| 可选图片分析 | 配置 `WEMUSE_VLM_PROVIDER`、`WEMUSE_VLM_MODEL` 和对应密钥。逐次勾选才会外发图片。 |
| 按词查网页 | `WEMUSE_WEB_SEARCH=serpapi`、`WEMUSE_SERPAPI_KEY`。只传搜词，结果作为网页线索。 |
| 按词查商品 | 淘宝联盟应用凭证和推广位。用户主动点击时检索，结果可能包含推广链接。 |

外部服务可能有授权、地区、配额和费用限制。开启语言模型后，问题和所需上下文可能发送给服务商。图片、会话及本机存储说明见[使用指南](docs/GUIDE.md)。

## 开发与验证

前端使用 Next.js 15、React 19 和 TypeScript。后端使用 FastAPI、SQLAlchemy 与 SQLite。默认规则引擎支持离线搭配生成，首次启动会载入示例资料。

```bash
(cd server && .venv/bin/pytest -q && .venv/bin/python -m app.kb.eval)
(cd web && npm run lint && npm run build)
```

代码使用 [MIT 许可证](LICENSE)。示例参考图为项目自制的 AI 生成素材，单品图使用 SVG。字体、可选模型和第三方服务遵循各自的许可与条款。
