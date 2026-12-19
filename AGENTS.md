# WeMuse v2

这是免登录的移动 H5 穿搭演示。运行说明见 README，接口见 docs/SPEC.md，测试见 docs/QA.md。

- 前端位于 web，使用 Next.js、React、TypeScript 和 Tailwind。优先验证 390px 视口，兼顾窄屏、键盘和桌面。
- 后端位于 server，采用 FastAPI 与 SQLAlchemy。搭配规则在 app/engine，示例问答与识图在 app/kb，可公开分发的原创示例在 app/data/demo。
- 保留无密钥路径。外部模型须有超时和降级处理，图片外发需要用户主动选择。
- 不提交个人文件、凭证、上传内容、数据库、模型权重或无权分发的素材。仅提供空白配置模板。
- 区分示例设定、用户输入、图像推测和推荐。示例人物与品牌不得写成真实人物或在售商品。
- 修改接口时同步更新类型、文档和测试。提交前检查前端构建、lint、后端测试和示例问答评测。
