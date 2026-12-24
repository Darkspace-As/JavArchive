# 本地运行与验收

本轮使用 feat/codex-usable-app，迁移目标 0014_personal_viewings。使用新环境时按下方步骤启动，已有环境先备份并验证独立恢复。前端安装使用 npm ci，Vite 开发代理保留 Host。后文版本小节仅记录各版本当时的变更。

1. 安装 Docker 与 Compose v2。
2. 复制 .env.example 为 .env，设置随机密码。
3. docker compose config --quiet
4. docker compose up --build -d
5. docker compose ps
6. curl -f http://127.0.0.1:8080/api/v1/health
7. 打开网页，确认数据库与 API 状态。
8. docker compose stop db，确认健康接口返回 503；docker compose start db，确认恢复。
9. docker compose down 保留数据；不要使用 -v，除非明确需要删除数据库。

旧版本未设置身份认证；v0.2.0 新增单管理员，仍不允许公网访问。CI 应验证单元测试、前端构建、Compose 与真实数据库连通性。依赖直接版本已固定；前端传递依赖已提交 package-lock.json。

## v0.1.0
升级前备份数据库。Compose 会先运行 migrate 服务；该容器成功退出是正常状态。查看 docker compose logs migrate 确认迁移。打开 /api/docs 使用资料接口。CI 冒烟脚本只允许在独立测试库运行。禁止在个人库执行 CI 脚本或 down -v。

## v0.2.0
升级前备份；现有 .env 补充 ADMIN_USERNAME=admin 和独立 ADMIN_PASSWORD（至少 16 位，不得使用示例占位符）。保留原数据库密码。运行 docker compose up --build -d，确认 migrate 成功。浏览器登录；资料 API 需会话 Cookie。仅本机 HTTP，远程访问及 HTTPS 安全 Cookie 方案待后续验证。

## v0.3.0
沿用原 .env。Compose 后端构建上下文改为仓库根目录，以安装独立 SDK 和内置插件包。升级前备份，运行 docker compose up --build -d，检查 migrate 日志。登录后进入插件中心，用 Synthetic catalog 预览合成资料，确认计数不变；明确导入后再次导入应跳过。真实数据库请不要导入不需要的测试记录。CI 使用独立临时库验证。

## v0.3.1
保留 .env 与数据库卷，升级前备份。重建 Compose 后检查 0004_source_profiles 迁移。管理员登录后先启用 Synthetic catalog，再创建来源配置；确认离线预览不改变作品数，连续预览被 429 拒绝。未实现网络连通测试及定时任务。

## v0.4.0
保留 .env 与数据库卷，备份后重建 Compose；确认 migrate 完成 0005_collection_tasks，worker 为运行状态。使用独立测试数据库配置 Synthetic catalog 来源，提交后台导入并检查任务成功及作品数。重复执行会遵守来源间隔并跳过重复。停止 worker 时队列仍保存；重启后继续处理。不要向真实库导入不需要的合成数据。

## v0.4.1
备份后重建 Compose；检查 0006_schedules 迁移、worker 和 scheduler 容器。独立测试库中新建增量 Synthetic 来源，count=5、batch_size=2；启用 60 秒计划，确认首批 2 条、游标 2，下一批新增 2 条、游标 4。关闭计划不撤销已入队任务。不得对真实库运行合成测试。

## v0.4.2
备份后重建 Compose，确认 0007_metadata_merge 迁移。测试数据库使用两个 Synthetic 来源、相同 prefix、不同 title_prefix 与 fixture_description。默认仅补全，优先级模式可更新未锁定字段。手工编辑后应锁定，后续差异进入审核。接受过期建议应返回 409。真实库不要使用测试资料。

升级 v0.4.2 前请停用定时计划并等待已有任务结束。新版任务摘要包含优先级和策略，旧版未完成任务可能因摘要不匹配而失败，需要重新提交。插件版本变化可能重置增量游标，已有记录不会重复创建。

## v0.4.3
升级前备份并停用定时计划，确认活动任务结束。重建后检查 0008_task_reliability。使用独立测试库验证取消、重提、事件、质量中心与批量审核。自动重试和运行时并发保护需实际 PostgreSQL 测试。真实站点仍未接入。

## v0.5.0
备份后重建，确认 0009_search_indexes。大型现有库创建索引需要时间且可能阻塞写入，升级前停止调度及 Worker 并等待活动任务结束。检查搜索、组合筛选、日历、旧 API 与导出兼容。性能基准只在隔离测试库运行。

## v0.6.0
升级前备份，停止调度并等待活动任务结束；重建后确认 0010_personal 迁移。测试作品个人记录、收藏夹、关注、归档恢复与导出。个人快照含私人笔记，应安全保存；完整恢复仍使用数据库备份。

## v0.7.0
无需新增数据库迁移。备份后重建 web/API；localhost 安全上下文可验证 PWA，iOS 设备需可访问且可信的 HTTPS 地址。本版不改变宿主机监听与 Host 校验，也不授权公开部署。测试 320/390/768/1024/1440 像素宽度、键盘导航、深浅色、三语言切换、安装、离线提示及退出登录后缓存检查。

## v0.8.0
停用定时计划、等待任务结束、停止写入服务并运行主机备份；重建后确认 0011_system。安全中心心跳为循环指标，超过90秒显示 stale。执行独立恢复演练，见 backup.md。私有 HTTPS 仅在明确配置时启用，见 private-access.md。默认 Compose 端口不变。

## v1.0.0-rc.1
先确认候选提交、备份并验证校验值，停用计划、等待任务结束并停止写入服务；保持原数据库卷，重建后确认 Alembic head 为 0011_system。使用独立环境运行 CI 和恢复演练，禁止将合成测试导入个人库。候选版本不自动部署、不自动升级或切换数据库；未通过完整验收前不视为稳定版。

## RC.2
Python 构建使用 backend/constraints-ci.txt（RC.1 CI 已安装版本，不含哈希）；前端有 package-lock.json 时 npm ci，否则 npm install 并由 CI 保存实际生成的锁文件，待审核提交后固定安装。新增旧库升级 smoke，仅在明确的 CI 隔离项目运行。RC.1 已有真实 Compose、迁移和恢复成功日志，不代表 RC.2 已验收。

## RC.5
升级前停止任务并备份，迁移至 0013_plugin_approvals。Compose 新增 offline-runner 和 plugin_socket 卷，API 与 Worker 依赖 runner 健康；卷仅为 socket 通信，不是资料卷。不得删除数据库卷。重建所有服务保持发行包一致。队列旧摘要在升级后失效，需重新提交未完成任务；已完成资料保留。第三方插件安装升级见 ../plugins/operations.md。

## RC.6
无新迁移，仍为 0013_plugin_approvals。加密备份与状态报告配置见 backup.md，升级预检及独立验证流程见 upgrade.md。自动生产升级或回滚未实现。保留旧库和旧代码，禁止 down -v。

## RC.8
无新增数据库迁移。可选私有 HTTPS 见 private-access.md，预构建镜像见 images.md，Compose >=2.24.4。保持默认仅本机访问，升级前备份。实际部署须管理员在自己的授权环境执行，不自动打开外部入口。
