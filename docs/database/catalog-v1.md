# 核心数据模型 v0.1.0
11 张业务表：works、work_identifiers、people、studios、publishers、series、tags、sources、work_people、work_tags、metadata_history。另有 Alembic 版本表。

内部 UUID 与外部标识分离。当前每作品一个规范化 namespace + identifier，全局唯一；NFKC + casefold，保留其他符号，不能以标题自动合并。人员和其他字典当前按规范化名称唯一，同名实体区分与多标识、别名留给后续版本。作品支持多人员、多标签及单制作商、发行商、系列、来源。外键禁止删除被引用实体。作品删除为归档，可恢复；归档记录不释放编号。作品历史保存创建、修改、归档和恢复快照，不记录字典的独立编辑历史。字段级来源和多源冲突合并在 v0.4.0。

导入为单事务、最多 500 条；重复编号跳过，不覆盖；有错误则回滚整批。并发冲突返回 409，可重试。JSON 与 CSV 按页导出未归档作品，UUID 引用仅适用于同一数据库；不等于完整数据库备份。跨实例实体映射后续实现。
