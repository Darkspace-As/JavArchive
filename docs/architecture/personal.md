# 个人资料管理 v0.6.0

单管理员工作区。personal_records 以作品 UUID 为主键，保存 favorite、rating（1–10 或空）、watch_status、note（最多10000字符）、personal_tags（最多30项）、revision、updated_at。GET 未保存作品返回默认值，不创建记录；PUT 全量保存需传当前 revision，旧版本返回409。作品归档不删除个人记录，个人标签独立于目录标签。来源更新仍只操作原资料表。

personal_collections 使用规范化唯一名称，personal_collection_items 使用复合主键。添加/移除成员幂等；删除收藏夹只删除其成员关系，不删除作品。关注使用三张带外键的表（人员、制作商、系列），删除关注中的字典项需要先取消关注。关注是本地清单与关联作品入口，不自动订阅外部服务，也没有推送。个人事件仅记录操作类型、目标ID与时间，非浏览跟踪，不记录笔记内容。

管理员 API /api/v1/personal：
- GET/PUT /works/{id}：个人记录；GET /records?favorite=true&status=&limit=&offset=
- GET/POST /collections；PUT/DELETE /collections/{id}；GET /collections/{id}/items；PUT /collections/{id}/items/{work_id} {enabled}
- GET /works/{work_id}/collections（分页成员状态）
- GET /following/{kind}；GET/PUT /following/{kind}/{id}（PUT {enabled}）
- GET /summary、/events、/export

统计包括已保存记录（包括清空后保留版本的记录）、收藏、评分、笔记、观看状态、收藏夹及关注。包含已归档作品的个人记录。JSON 导出 schema_version=1，包含作品规范标识、个人记录、收藏夹及成员、关注、事件；每节最多10000行，文件最多20MB，超限返回413，不静默截断。无账号密钥或插件配置。导出不等于完整数据库备份；不支持直接快照导入、跨设备同步或多用户权限隔离。并发导出非全局一致快照。浏览器只在主动操作时下载，服务端不额外保存导出文件。

导出逐批读取并累计序列化字节预算；超限明确拒绝。最终文件不保存在服务端。保存个人记录时禁用编辑控件，关注变更后刷新个人统计及清单。


## 私人观看日记（整合分支候选）

0014_personal_viewings 增加独立日记表。每次仅在用户主动填写日期后记录，不依赖浏览、来源更新或观看状态；同一作品可记录多次。同一个作品与客户端 UUID 的重复提交幂等，不同日期使用相同 UUID 返回 409。删除日记不删除作品、评分、收藏、笔记或其他记录，不写入操作历史。旧备份仍可能含已删记录。无自动追踪、媒体访问或外部数据请求。

- GET /api/v1/personal/works/{work_id}/viewings：分页、次数、最近日期。
- PUT /api/v1/personal/works/{work_id}/viewings/{id}：JSON viewed_on（ISO 日期），幂等保存。
- DELETE /api/v1/personal/works/{work_id}/viewings/{id}：幂等删除。
- GET /api/v1/personal/summary：新增 viewings 总数。
- 原个人 JSON 导出 schema_version 1 增加可选 viewings 数组；旧字段保持不变，原大小/行数限制保持不变。导出是敏感明文，非加密备份。

所有 API 继承管理员认证和 no-store；不新增公开接口。迁移只新增表和索引，降级需备份恢复。Web 编辑页提供日期输入、次数和手工删除；重试 UUID 仅保存在当前页面，刷新后不可恢复未确认请求，应先检查列表再重试。实际 PostgreSQL、浏览器及设备验收仍待 CI。
