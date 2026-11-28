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
