# v1.0.0 正式发布验收

当前候选：v1.0.0-rc.2。基线 v0.8.0 commit b08ef1c528c0218e8d2937775ba57f6f1cb5f488。仅确认候选代码、静态一致性与已记录的局部测试，不宣称全量运行成功。

| 验收项目 | 当前结论 |
|---|---|
| 11 个迁移的 revision/down_revision 链 | 已读取实际文件，链连续；未执行真实迁移 |
| 版本一致性及 Python 语法检查 | 候选六个版本文件已核对一致；全仓库语法检查需在完整 checkout 运行 |
| 请求验证错误脱敏 | 最小 FastAPI 应用三个请求检查通过；仓库认证回归待 CI |
| 既有后端 pytest、ruff | RC.1 CI 39 项通过，ruff 通过；RC.2 待验收 |
| 前端 TypeScript/Vite、Node tests | RC.1 CI 通过；RC.2 待验收 |
| PostgreSQL/Compose 全链路 | RC.1 隔离 CI 通过；RC.2 新增旧库升级演练待运行 |
| 任务定时、增量、合并、个人保护 | RC.1 合成 smoke 通过；RC.2 待验收 |
| 实际 pg_dump / pg_restore 演练 | RC.1 CI 恢复演练通过；RC.2 待验收 |
| 真实授权在线来源 | 未接入；没有已确认的目标和授权访问方式 |
| PostgreSQL 10万条性能 | 基准脚本存在，待运行 |
| iPhone/iPad 与浏览器、私有 HTTPS | 待真实设备验收 |
| 国际化 | 部分覆盖，未完整 |
| 插件隔离、备份加密和自动升级 | 非完整沙箱；备份未内建加密；无自动回滚 |
| 源码候选打包 | RC.1 CI 产物已生成（artifact 15292449233）；RC.2 待验收 |
| 正式 tag、Release、镜像 | 未发布 |

已通过 GitHub Actions run 46218446175 的作业及实际日志核实 RC.1 四项作业成功，后端 39 passed，备份工具 4 passed，前端生产构建及 Compose 恢复演练通过。RC.2 新增检查尚未运行；本地环境无 Docker/PostgreSQL。真实来源、实机、私有 HTTPS 和生产性能仍未验证。

## 放行流程

1. 在 GitHub Actions 运行 CI，确认 backend/frontend/integration 三个作业全部成功；候选源码产物才会生成，核对 SHA-256。失败必须修复并重新运行。
2. 在隔离 PostgreSQL 环境测试旧库升级至 0011_system、新库安装、恢复和并发任务；运行 backend/scripts/benchmark_search.py，记录实际延迟。
3. 真实设备验证登录、主题、语言、PWA、私有 HTTPS、备份恢复与会话撤销。
4. 确认真实在线来源的许可、字段范围、网络边界、限流与错误行为，采用合法接口或授权数据源；实现后测试采集、增量与合并全链路。无确认来源时不伪造接入。
5. 复核依赖安全、隔离限制、文档及所有 P0 项。只有实际验收达到稳定要求后，统一稳定版本号、生成正式 tag、Release 和私有镜像。当前不自动创建这些发布资源。

所有破坏性演练必须仅在可丢弃测试库，现有资料不被清理。详细历次局部测试见 docs/devlog。
