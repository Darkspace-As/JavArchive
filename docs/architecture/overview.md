# 架构概览

采用模块化单体，API、调度器和 Worker 将共享核心领域模型；初期只启动 Web、API、PostgreSQL。

- API：FastAPI / Pydantic / SQLAlchemy。
- 前端：React + TypeScript + Vite；后续引入 Tailwind、shadcn/ui 与 PWA。
- 持久化：PostgreSQL，所有业务表通过 Alembic 迁移。
- 数据域：作品、人员、机构、标签、来源、个人记录；内部 UUID 与外部标识分离。
- 插件：可信 Python entry points 优先；第三方进程隔离后续实现。
- 导入流程：验证 → 标准化 → 实体匹配 → 字段级合并 → 审核 → 事务入库。
- 用户编辑与来源资料分离；锁定字段不自动覆盖。

v0.1.0 新增独立 catalog 模块与 Alembic 初始迁移，字段级来源及插件运行时仍未实现。后续不依赖具体数据源或云厂商。

v0.2.0 新增 security 模块、单管理员会话表及 React 管理页面。认证独立于 catalog，下一阶段插件不得绕过授权。

v0.3.0 新增独立 SDK 包、安装包 entry point 发现、可信插件配置和同步子进程执行。核心拥有数据库写入权；插件仅返回结构化提案。后台队列、调度、来源授权及隔离容器仍待后续交付。

v0.3.1 增加 sources 服务模块与 source_profiles 表；与现有 sources 资料字典分开。独立配置引用插件能力，核心按字段筛选预览。后续任务引擎使用来源 ID；现阶段无自动入库、游标或调度。

v0.4.0 增加 collection_tasks 持久化队列、独立 Worker、来源锁与事务导入，见 task-engine.md。仅离线来源，不含在线抓取。

v0.4.1 加入独立 Scheduler，数据库保存固定间隔计划；调度事务只创建任务，Worker 完成入库和游标更新。参见 scheduler.md。

v0.4.2 新增字段级来源、锁定和合并冲突；后台入库通过合并服务，事务同时保存资料、来源、冲突、任务状态和游标。参见 metadata-merge.md。

v0.4.3 新增 task_events、任务重试与取消、批量审核和只读数据质量 API，参见 task-reliability.md。

v0.5.0 使用独立 catalog.search 查询层、PostgreSQL simple 全文 GIN、稳定分页和批量关系读取；保留旧 API 路径。见 search.md。

v0.6.0 新增独立 personal 模块与表，不参与来源合并或插件数据模型。单管理员工作区使用作品 UUID 和关系外键保存个人资料，详见 personal.md。

v0.7.0 前端增加响应式导航、PWA 静态离线提示与局部国际化，不变更数据库或业务 API。见 mobile-pwa.md。

v0.8.0 新增 security_events 与 service_heartbeats。主机运维备份工具不经过 Web/API；恢复生成新数据库，不切换当前工作区。插件资源限制仍非沙箱。

## v1.0.0-rc.1
候选阶段不新增业务数据库表，保留 0011_system。增加静态一致性检查、CI 候选打包门槛和正式使用文档。在线来源仍仅有离线能力边界，未接通真实站点。
