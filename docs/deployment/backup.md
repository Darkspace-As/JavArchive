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

## RC.6 加密与保留

宿主机安装 GnuPG 2.2+。首次在仓库和备份目录之外创建高熵密钥（已有密钥绝不能覆盖）：

```sh
umask 077
mkdir -p "$HOME/.javarchive-secrets"
(set -C; python -c 'import secrets; print(secrets.token_hex(32))' > "$HOME/.javarchive-secrets/backup.key")
chmod 600 "$HOME/.javarchive-secrets/backup.key"
python scripts/backup.py --key-file "$HOME/.javarchive-secrets/backup.key" create
python scripts/backup.py list
python scripts/backup.py verify backups/<实际目录>
python scripts/backup.py --key-file "$HOME/.javarchive-secrets/backup.key" restore-new backups/<实际目录> --confirm-trusted-backup
```

首次生成密钥后另存独立安全副本。格式2使用 GnuPG AES256、迭代盐化 S2K，密钥不进入数据库、网页或环境变量。加密过程暂存明文 dump，解密也使用私有临时目录；建议宿主机及 TMPDIR 使用加密磁盘并留足空间，异常退出可能留下明文残留。成功后仅保留密文和 manifest；旧格式1仍可读，未提供 key 时仍创建明文备份。verify 仅校验文件完整性，不证明可解密或恢复成功。恢复须用正确密钥且通过 GnuPG 校验，再创建新库。禁止恢复不可信归档。

保留策略：`python scripts/backup.py prune --keep 7` 先列候选；核对并确认已有独立可恢复副本后，才添加 `--apply`。至少保留2份加密备份，遇损坏备份拒绝清理，不删除旧明文备份。仅在可信私有目录串行运行，不与其他备份/清理进程并行。可用系统定时任务运行带 --key-file 的 create 或 loop；默认没有自动删除。

网页状态（可选）：仓库根执行 `mkdir -p backup-status && chmod 755 backup-status`；使用 `docker compose -f compose.yaml -f compose.backup-status.yaml up -d --build`。宿主机备份命令加 `--status-dir backup-status`（位于子命令前）。目录只能包含聚合状态，不要把密钥、归档或其他文件放进去。报告显示最近一次检查与数量，不代表调度仍运行。宿主机 cron/loop 自行负责执行和告警。

远程备份可由管理员将已加密的整个备份目录复制到授权私有存储，并在目标机器再次 verify 和独立恢复；本版没有自动网络传输、第三方云账号或远程存储凭证管理。密钥分开保管。


## 整合候选：恢复前预检查

文件大小和 SHA-256 只能证明内容与 manifest 一致。新增宿主机命令（备份及密钥均由操作者自己保管，路径为占位示例）：

```sh
python scripts/backup.py --key-file "$HOME/.javarchive-secrets/backup.key" preflight backups/<实际目录> --confirm-trusted-backup
```

旧明文格式1不需要 --key-file；加密格式2必须提供正确密钥。命令严格检查 manifest 字段、重复键、格式、时间、大小及校验和，随后用 GnuPG 解密并调用 Compose 数据库容器内的 pg_restore --list 检查归档目录（TOC）。只输出聚合状态，不输出数据库对象名、密码或明文；不创建数据库、不执行恢复、不修改原备份。退出码非零表示检查失败；成功报告 restored=false，仍不能证明全部数据块可读或实际恢复成功。

restore-new 自动执行相同前置检查，成功后才创建随机隔离数据库，且复用同一已解密临时文件。解密文件位于私有临时目录，正常/异常返回清理，系统强制终止或断电仍可能遗留；使用加密磁盘。现有可信目录、无并行修改及禁止不可信归档的要求不变。manifest 格式1/2 的历史脚本生成字段均保留，不接受非标准附加字段。保留策略按 UTC 时间排序，仍需人工确认独立可恢复副本；不自动清理明文备份。CI 增加恢复前检查及观看日记合成记录的恢复断言。实际 PostgreSQL 和完整 CI 验收待执行。
