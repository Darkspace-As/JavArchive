# 定时调度与增量同步

每个 source profile 最多一个 collection_schedules 记录，默认关闭。管理员 GET/PUT /api/v1/schedules/{source_id}，请求 {enabled, interval_seconds}。固定间隔 60–604800 秒，且不低于来源最小间隔；支持 full/incremental，lookup 不可定时。首次启用及重新保存后从当前时刻加间隔。每天/每周表示 24/168 小时，不是日历定点。

独立 Scheduler 每 5 秒查询到期计划，使用 PostgreSQL 来源行锁、计划行锁、已有活动任务检查，将入队与下次时间同事务提交。重启后过期计划最多补一次，不追赶全部错过的周期。已有任务或来源失效则记 active_task/source_unavailable，下次周期重查。禁用计划阻止未来入队，不取消已排队任务。任务记录 manual/scheduled。多个调度进程并发行为需 PostgreSQL 实测。

增量游标绑定 provider ID、版本、参数和字段。请求 cursor 为空代表初始位置。插件必须返回 next_cursor，有数据时不得原地不动。来源预览不推进游标。Worker 事务同时保存作品、游标、任务成功；失败保留原游标，重复编号跳过。配置变化时旧游标失效，下次从头同步；旧资料不覆盖。SDK 1.2 向后兼容没有增量能力的插件。当前仅用离线合成样本验证分页，不代表已接入网站。尚无日历调度、在线来源、多源更新或自动失败退避。
