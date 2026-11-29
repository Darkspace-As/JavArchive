# 数据库备份与独立恢复

宿主机 Python 3.12+、Docker Compose。仓库根目录执行：

```sh
python scripts/backup.py create
python scripts/backup.py verify backups/<实际目录>
python scripts/backup.py restore-new backups/<实际目录> --confirm-trusted-backup
```

备份使用 PostgreSQL pg_dump custom 格式、无 owner/ACL、保留 schema 和资料、插件配置、任务及个人数据；排除 admin_sessions 与 service_heartbeats 的数据。先写私有临时目录，成功才重命名；文件0600，目录0700，SHA-256 与字节数写入 manifest.json。校验可检测偶然损坏，不能证明来源可信。仅恢复自己创建、可信且未被篡改的备份；pg_restore 可执行数据库对象代码，禁止恢复不可信文件。备份未加密，建议使用加密磁盘和独立加密副本，.env 及部署配置另行安全保管。

定期执行：`python scripts/backup.py loop --hours 24`，默认关闭，启动立即备份，之后按小时固定间隔，进程停止则不继续；失败退出，由宿主任务管理器告警。可使用系统 cron/服务管理器运行 create；不要同时启动多个备份循环。无自动删档，管理员负责容量与保留策略。最低剩余256MiB仅是保护，不保证够用。

restore-new 校验后随机创建 javarchive_restore_... 新库，用单事务恢复；不删除现有数据库、不自动切换。失败保留隔离库以供排查。实际迁移：先检查版本、恢复库完整性及数据量；停止 web/api/worker/scheduler/migrate，备份原库，确认恢复库的任务、来源启停、用户密码及版本后，由管理员修改 POSTGRES_DB，重新启动并迁移。原库保留用于回滚。不要在验证前启动恢复库的 Worker/Scheduler。不要执行 down -v。跨版本、旧版归档及生产数据库切换需独立演练。

备份脚本需要主机 Docker 权限；执行前确认当前 Compose 项目及数据库配置正确。备份目录须为可信本机目录，避免在其他进程可修改的目录恢复。备份文件校验不是数字签名。文件保留期及空间监控由管理员负责。

RC.4 私有封面与别名存储在 PostgreSQL，完整 pg_dump/pg_restore 包含它们；JSON/CSV 和个人导出不包含这些新表。注意磁盘容量，迁移到 0012_enrichment 前创建并校验备份。
