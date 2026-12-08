先读 AGENTS.md（项目正文、红线、分工），再读 docs/SPEC.md 与 docs/TASKS.md。本文件只写 Antigravity 的专属职责。

## Antigravity 专属职责
- 文档：README.md（有人味、讲清楚为什么做）、docs/METRICS.md（用户视角的穿搭指标体系）、docs/QA.md（验收记录）。
- 审阅：对照 REVIEW.md 与 SPEC 审代码和文案，问题写进 docs/QA.md，不直接改 `web/` `server/` 代码。
- 浏览器验收：用 Built-in Browser 打开 http://localhost:3000，按 SPEC 主路径点一遍，截图存 docs/qa/。
- 多模态：看截图评审视觉与可用性；如需示例参考图，只生成无真人面孔、无 logo 的图到 web/public/refs/。
- 不执行 git commit / push；完成后在 docs/TASKS.md 勾选并写一句交接说明。
