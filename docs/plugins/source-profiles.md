# 来源配置契约

来源配置与作品 sources 字典分开，每个 profile 有 UUID，可针对同一个已安装插件设置不同的名称、参数、模式和字段。保存配置不执行插件。默认停用；启用需要 authorized=true 且 authorization_note 非空，插件本身也必须启用才能预览。授权声明由管理员负责，不代表平台独立核实。

API 均要求管理员会话：
- GET /api/v1/source-profiles/providers：已审核离线 provider 的能力、配置 schema。
- GET/POST /api/v1/source-profiles：分页浏览、新建。
- GET/PUT /api/v1/source-profiles/{id}：详情、整条配置更新；停用保留配置。
- POST /api/v1/source-profiles/{id}/preview：空对象用于 full，lookup 需 identifier。
- 预览间隔 15–86400 秒，持久化最近开始时间与状态；连续调用返回 429，失败也计入间隔。此限制不是跨来源的网络速率控制。

v0.3.1 初始支持离线合成 provider 的 full（完整的小批样本）与 lookup，基础字段 namespace/identifier/title 固定；可选字段受插件能力限制。incremental/repair 枚举保留，实际不支持时返回 422。预览返回选定字段，不写 works 表。无网络请求、自动导入、计划任务、真实站点连接测试。配置禁止保存秘密。

下一版将加入持久化任务状态、独立 Worker 与授权来源导入流程，之后处理调度、游标及数据合并。

## v0.4.1
已加入后台导入、固定间隔调度及 incremental；仍无真实站点连接。预览使用当前有效游标，不写作品或游标。来源详情返回最近保存的 sync_cursor/sync_key；配置或插件版本变化可能使旧游标失效，下次增量从初始位置开始。计划请参见 ../architecture/scheduler.md。

## v0.4.2
来源配置增加 priority（0–100，默认50）及 merge_policy（fill_only 或 priority）。后台任务按字段处理，预览仍不写数据。策略修改使旧排队任务配置摘要失效；不会自动重新处理已同步批次。需要重新收集时，可改用全量来源或新建来源配置。

## RC.3
GET /providers 可列出已登记的内置在线来源及 feed_aliases，不返回 URL。JSON 配置只接受 feed 别名；模式为 incremental，每个别名一份来源配置，启用时最小间隔60秒。预览不写作品或游标，后台任务成功才提交资料及游标；失败保留游标并按策略重试。真实外部来源未配置；在线全量、lookup、repair、HTML 和认证接口不支持。详见 authorized-json-feed.md。
