# 多来源字段合并 v0.4.2

身份匹配仅使用规范化 namespace + identifier，不猜测标题、同名人物或跨命名空间关系。字段范围 title、release_date、duration_minutes、description、source_reference；按来源已选字段筛选。当前 SDK 不提供人员、标签等关联字段自动合并。归档记录跳过。

## 合并策略
- 空值（null、纯空白）不覆盖现值。
- 已有非空且未追踪的历史值视为 legacy、默认锁定；旧空值可补全。
- 手动新建非空字段、手动编辑变更字段（含清空）自动标为 manual、锁定。未变更字段保持状态。手动 JSON/CSV/直接插件导入的新资料视为人工导入，重复仍跳过。
- 锁定字段收到不同非空值：保留并创建冲突。相同值不改变归属。
- 未锁定空字段自动补全。
- fill_only（默认）保留已有非空字段并创建冲突。
- priority 策略仅允许同一来源更新，或较高优先级覆盖上次记录的优先级；显式解锁且无历史优先级也可更新。优先级相同的不同来源进入审核。优先级是写入时快照，改变设置不回溯。
- 更新值及来源、冲突、任务结果、游标同事务提交。并发按作品行锁串行；新编号并发唯一约束冲突可导致整批失败，后续重试恢复。

## 审核
冲突 fingerprint 由作品、字段、来源、原值/字段版本及建议值生成，同状态重复建议不重复入队；接受/拒绝保留记录。接受需原值和字段版本未变化，且作品未归档；接受后锁定，记录人工审核来源。拒绝不更改资料；可拒绝过期冲突。旧冲突不会自动清理，历史和完整审计界面后续增强。来源名称为当前配置名称，任务关联保留原始任务。

## API
管理员会话：
- GET /api/v1/works/{id}/provenance
- PUT /api/v1/works/{id}/provenance/{field}，{locked:true/false}
- GET /api/v1/merge-conflicts?status=pending&work_id=&limit=&offset=
- POST /api/v1/merge-conflicts/{id}/resolve，{decision:"accept"|"reject"}

后台任务统计 created/updated/skipped 对每条输入记录互斥计数；conflicts 为本次新增字段冲突数，可能与 updated/skipped 同时出现。自动合并只走来源后台任务。缺失字段在同步时补全，不等于独立 repair 采集模式。真实网络来源未接入。

历史快照 `_context` 记录创建/合并的来源、任务及字段，锁定操作记录字段名，接受审核记录冲突 ID。旧快照不补造来源。冲突基准还绑定作品命名空间及编号，改编号后旧提案失效。
