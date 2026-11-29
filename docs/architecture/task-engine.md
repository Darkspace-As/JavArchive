# 后台任务引擎 v0.4.0

API 仅接受已启用且记录授权说明的离线来源。每来源最多一个 pending/running 任务；PostgreSQL 来源行锁串行化入队。任务记录来源配置摘要，执行前重新校验；配置改变后需新建任务。支持 full 和 lookup。无真实网络访问、调度或跨来源合并。

状态 pending → running → succeeded/failed。Worker 使用 SELECT FOR UPDATE SKIP LOCKED 领取、提交 60 秒租约及随机领取令牌，执行时重新锁定任务、来源及插件配置行。持锁期间子进程限时 15 秒，核心校验输出；数据库导入和成功状态同事务提交。进程崩溃时未提交数据回滚；租约过期后可重新领取，最多三次中断领取。普通执行失败直接失败，人工重提；自动退避、取消、细粒度日志将在 v0.4.3 加入。失败错误仅固定文本。SQLite 测试仅验证功能，不证明 PostgreSQL 并发安全。

任务遵守来源最小间隔（最近预览或成功采集起算），等待时回到 pending，不消耗领取次数。失败不记录成功采集时间；网络请求级限流尚未实现。插件执行过程占用数据库连接，当前只适用于少量有界任务，后续需实测并优化。字段按配置过滤，重复编号跳过，不改已有作品；尚无字段级来源或合并。

API（管理员会话）：POST /api/v1/tasks {source_id, identifier?} 返回 202；GET /api/v1/tasks?status=&limit=&offset=；GET /api/v1/tasks/{id}。Worker 通过 python -m app.tasks.worker 独立执行。网页每 5 秒刷新任务列表。禁止将未完成测试标记为通过。

## v0.4.1
支持 incremental、manual/scheduled 触发类型和独立 Scheduler。有效游标绑定来源配置与插件版本，成功入库时与任务状态一起提交；失败回滚后保留原游标。定时触发见 scheduler.md。

## v0.4.2
Worker 改用字段级 merge_batch；created/updated/skipped 为记录计数，conflicts 为新建冲突字段数。冲突与资料、任务成功、游标同事务提交，未处理冲突不阻止其他字段补全。普通 JSON/CSV 及插件中心直接导入仍保持跳过重复策略。

## v0.4.3
任务可靠性升级：超时及 OperationalError 最多 3 次领取，30/60 秒指数退避且不低于来源最小间隔；普通配置、输出及插件进程错误直接失败。取消仅在能取得任务锁时执行，已持锁运行事务不能强制中止。手动重提创建新任务，详见 task-reliability.md。
