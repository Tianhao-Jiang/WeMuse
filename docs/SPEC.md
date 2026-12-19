# WeMuse v2 · 公开演示版
从穿搭练习、场合、照片或问题开始。样图为自制示例，人物、品牌、场次与价格均为虚构示例。保存练习笔记只写入当前浏览器。生成与修改搭配沿用[搭配接口](OUTFITS.md)。

## 页面与行为

- `/` 显示四组对照练习。选项在同页切换时保留，主动保存后才写入浏览器。练习生成沿用已有参考图 ID 和锁定单品，不传天气。
- `/create?source=scene` 直接选场合。搭配支持替换、调整和回看。
- `/scan?intent=style` 从穿法开始，`/scan` 从找款开始。两种视图共享选区，最多两件。修改词条使旧搜索结果失效。切换视图不发起新的外部请求。
- `/ask`、`/brands`、`/outfits` 和 `/topics` 使用[公开示例](../server/app/data/demo)。资料中的可核对项指向相应的示例条目，不代表真实世界发生的事件。

## HTTP 接口

每个路径以下表所列的 `/api` 前缀为准。错误格式为 `{error:{code,message}}`。访客标识为 `X-WeMuse-Session` 的 UUID。未设置时服务可下发访客 Cookie。请求字段和返回类型见[前端类型](../web/lib/kb-types.ts)及[客户端](../web/lib/kb-api.ts)。

| 用途 | 方法与路径 | 约定 |
| --- | --- | --- |
| 发现与资料 | GET /api/feed、/api/brands、/api/kb/people、/api/kb/looks、/api/kb/topics | 列表支持分页，资料附引用。 |
| 问搭 | POST /api/ask | 传 query，可带 thread_id、client_turn_id、image_id 与 profile。返回按序排列的 blocks，末块为 citations。 |
| 问答记录 | GET 或 DELETE /api/ask/threads/{id} | 限当前会话。 |
| 识图 | POST /api/kb/images/parse | multipart 文件 file，最大 8 MiB。布尔字段 single_item 与 allow_external 默认关闭。返回 image_id、version、expires_at、mode、palette、items 和 questions。 |
| 确认或移除 | PATCH 或 DELETE /api/kb/images/{id} | 编辑带版本与观测编号。 |
| 可选项 | GET /api/kb/images/options | 款式、颜色、细节词表和可用搜索渠道。 |
| 本地整理 | POST /api/kb/images/{id}/search | 提交版本、观测编号、款式、颜色、至多五个细节、预算和可选品牌开关。返回 queries、styling 和兼容用空 products。 |
| 网页线索 | POST /api/kb/images/{id}/web | 用户主动查询，预算须为空。仅标题匹配的特征可作线索。 |
| 联盟查询 | POST /api/kb/images/{id}/taobao | 增加精确或放宽搜索的 kind。价格以平台确认为准。 |

默认关闭外部模型和商品服务。服务端保留对会话、观测版本、选项、链接和金额的校验。联网查询失败时仍可使用本地搜词。
