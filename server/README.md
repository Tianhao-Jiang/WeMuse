# WeMuse v2 后端

在 server 目录中使用 Python 3.12。

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8000
```

复制 [.env.example](.env.example) 为本机的 `.env` 后，可使用 `--env-file .env`。从项目根目录运行 `./dev.sh` 也会加载该文件。无需密钥即可使用搭配、示例问答和手动找款。默认数据库是 `var/wemuse.db`，也可通过 `DATABASE_URL` 配置。详见[使用指南](../docs/GUIDE.md)。

## 可选的图片分类与文字识别

```bash
.venv/bin/python -m pip install -r requirements-vision.txt
.venv/bin/python scripts/setup_local_vision.py
```

安装脚本下载指定版本的 [CLIP 模型](https://huggingface.co/Xenova/clip-vit-base-patch32)，校验文件并生成分类索引。重启后端后，单品识别可在服务器本地运行。安装步骤需要网络，推理时只读本机文件。未安装或资源繁忙时仍可取色和手选品类。

macOS 上可选用本机 Vision 识别衣身文字。运行 `mkdir -p var` 和 `swiftc scripts/garment_ocr.swift -o var/garment-ocr` 后重启。只展示与当前资料库中唯一品牌规范名匹配的线索。默认资料库为虚构品牌，不能用于真实品牌鉴定。

## 运行测试

```bash
.venv/bin/pytest -q
.venv/bin/python -m app.kb.eval
```

视觉依赖未安装时，相关测试会跳过。评测基于 [5 个示例问题](eval/questions.jsonl)。默认使用临时数据库，首次启动时无已发布记录的数据库会载入 [demo](app/data/demo)。单元测试使用独立夹具，不会加载到应用。
