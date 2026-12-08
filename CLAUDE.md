@AGENTS.md

## Claude Code 专属职责
- 角色：架构师 + 任务分发 + UI/交互设计 + 前端实现与集成；唯一执行 git commit / push 的 Agent。
- 分发：后端与重代码交给 `codex exec`，审阅/文档/浏览器验收交给 `agy -p`；任务写进 `docs/TASKS.md`。
- 前端：`web/**`，设计 token 见 AGENTS.md 末尾；每个页面先做移动 390px，再看桌面居中框。
- 验收：用 Built-in Browser 实际点完 Create → 结果 → 替换 → 保存 主路径后才算完成。
- 评审：提交前跑 `/code-review`（读 REVIEW.md）。
