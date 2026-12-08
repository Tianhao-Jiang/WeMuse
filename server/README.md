# WeMuse 后端

## 运行

在仓库根目录执行。

```sh
cd server
/opt/homebrew/Caskroom/miniforge/base/bin/python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8000
```

服务启动后可访问 `/api/health` 和 `/docs`。测试命令为 `.venv/bin/pytest -q`。
前端用 `X-WeMuse-Session` 传会话 UUID。本地直接调用时也可复用服务下发的会话 cookie。

默认数据库为 `server/var/wemuse.db`，上传图片存放在 `server/var/uploads/`。
`DATABASE_URL` 可指定 SQLite 或 PostgreSQL。支持 JPG、PNG、WebP，单张上限 8 MiB。

## 目录

- `app/api/` 按资源组织接口，数据契约在 `app/models.py` 和 `../docs/SPEC.md`。
- `app/db.py` 按会话保存造型版本、交互、记忆及名片。
- `app/engine/` 负责参考图解析、候选召回、搭配检查、七项排名和解释。
- `app/data/` 含单品目录、八份风格公约、参考素材索引、滑卡和风格拆解。
- `tests/` 覆盖种子数据、硬约束、自然语言、记忆生命周期和接口。

## 规则引擎

参考图先用 Pillow 量化色板，再按配色和局部色块推测风格与单品轮廓。图片能支持的材质判断标记为 `image_inferred`。
引擎先过滤温度、雨雪、面试正式度、排除项和偏好记忆，再按公约与用户风格占比召回。
稳妥、个性、突破各有权重，替换与修改会复查整套。相同输入和 seed 会选出同样的单品组合，每次请求创建独立造型。

SSE 默认事件间隔 350 毫秒，可用 `WEMUSE_STREAM_DELAY_MS` 调整。默认无需外部密钥。
可用 `WEMUSE_LLM=openai|gemini` 配合相应密钥，从目录规则生成的候选中选择标题。请求超时 8 秒后沿用规则标题。SSE 在首张造型发送前采用已返回的标题。

今日推荐使用北京冬季固定天气。资格进度以 Asia/Shanghai 日期计算，演示会话预置三个活跃日。
在「穿过」或「不适合」互动中提交「材质：袖口过厚，抬手时受限」这样的维度和具体观察，可计入结构化试评。
