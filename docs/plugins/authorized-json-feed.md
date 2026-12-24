# RC.3 授权 JSON 来源

内置插件 javarchive.authorized-json，默认关闭，独立的增量 provider。适用于自己拥有或明确获准自动获取的结构化 JSON 接口，不是通用网页抓取器。不要登记无许可接口，不填写密码、Token、签名或秘密 URL；当前只支持无需认证的获授权 HTTPS API。

## 服务器配置

在 .env 中填写（以下为不可用的占位域名，不是真实来源）：

```dotenv
JAVARCHIVE_HTTP_FEEDS='{"example":"https://your-authorized-host.example/catalog"}'
```

API、Worker、Scheduler 需同时重建/重启以读取一致配置。每个别名一份来源配置，别名对应独立命名空间 feed.<alias>，更换数据集必须使用新别名，不要将旧别名重新指向不同数据集。变更 URL 会使旧游标和待执行任务摘要失效；不会删除既有数据。

在插件中心启用 Authorized JSON feed（配置可用 {}，不能在此直接运行）。数据采集中心新建来源、选择该插件，填写 {"feed":"example"}，模式 incremental，确认授权并注明依据，选择字段及合并策略，间隔至少60秒。保存后可预览，随后提交后台任务或设置定时计划。预览不会写库，也不会推进游标；预览后仍要遵守最小请求间隔。

## HTTP 契约

GET 已登记路径，第一次 query 为 limit=100，后续额外带 URL 编码的 cursor。HTTP 200 application/json，不接受重定向、压缩、其他端口或外部 URL。返回结构示例（合成资料）：

```json
{
  "works": [
    {"identifier":"DEMO-001","title":"Synthetic example","release_date":"2025-01-01"}
  ],
  "next_cursor":"page-2"
}
```

每页最多100条，响应不超过1MB；必填 identifier/title，允许 release_date、duration_minutes、description、source_reference。核心分配命名空间；严格验证字段。游标非秘密、最多500字符，有记录时必须推进；没有新记录可返回空 works 与当前游标。每个任务只读取一页；计划后续任务继续读取，不在一次任务无限翻页。资料与游标在同一成功事务提交，失败不推进。手工字段锁与私人笔记保持原有保护。

## 网络和失败保护

只允许服务器预登记的 HTTPS DNS 地址（默认443），公共 IPv4 验证、固定地址直连、TLS 主机证书验证，不跟随重定向、不使用代理或传递秘密环境变量。单次 socket 超时5秒、插件进程总时限15秒。每来源最少60秒；同一任务429退避至少300秒，其他临时网络或5xx重试按原任务退避，最多3次；未解析 Retry-After，也没有跨别名全域名限流或持久网络缓存。配置更严格间隔满足接口许可；若需要特定 Retry-After、认证、全量/lookup、HTML 解析或适配专有协议，应在后续单独实现。网络错误记录脱敏状态，不输出请求 URL 或响应原文。

## 验收

默认登记表为空，此通用适配器没有已登记的真实站点，独立 TVmaze 适配器见[来源清单](sources-live.md)。测试使用模拟传输与合成数据，验证 URL/DNS、响应限制、授权、重复别名、预览、两次增量入库及限流保留游标。真实接口必须由管理员提供授权、接口文档、允许字段、频率和实际可访问环境，再完成两次真实同步及异常验证。禁止将合成测试视为真实站点验收。
