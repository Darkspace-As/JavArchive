# JavArchive

> Independent, self-hosted, extensible metadata catalog.

JavArchive 是独立、自托管、可扩展的影片资料数据库与个人资料管理平台，不依赖本地媒体文件。

**当前版本：v0.4.2（字段级资料合并，待运行验收）**。新增来源优先级、保守合并、字段来源、人工锁定及冲突审核。后台任务支持补全和受控更新；真实在线来源尚未接入。

## 技术栈

Python 3.12 · FastAPI · SQLAlchemy · PostgreSQL 16 · React 19 · TypeScript · Vite · Docker Compose

## 本地启动

前提：Docker Engine 与 Docker Compose v2。

```sh
cp .env.example .env
# 编辑 .env，设置数据库密码及独立管理员密码（至少 16 位，推荐 24 位以上随机字符）
docker compose up --build -d
docker compose ps
curl -f http://127.0.0.1:8080/api/v1/health
```

浏览器打开 http://127.0.0.1:8080。API 和数据库不直接暴露宿主机端口；网页默认只绑定本机。使用 .env 中 ADMIN_USERNAME 和 ADMIN_PASSWORD 登录。仍仅支持本机部署，禁止直接发布到公网。

停止：`docker compose down`（保留数据库卷）。

## 插件

登录后打开插件中心，选择内置 Synthetic catalog、JSON importer 或 Metadata normalizer，保存启用配置后预览或明确执行导入。合成测试资料非真实来源。停用插件不会删除已收录资料。

## 数据采集中心

先在插件中心启用 Synthetic catalog，再进入数据采集中心创建来源，填写合成测试授权说明，启用并保存后进行离线预览。当前内置合成来源支持全量样本、指定编号与增量同步；定时计划默认关闭，支持 60–604800 秒固定间隔。预览不写入数据库；明确提交后台导入后，Worker 验证并保存资料。后台任务中心展示状态与计数。定时计划可在来源详情中设置；测试时请使用独立数据库。

## 资料合并

来源默认仅补全空字段；可选择按优先级更新。作品详情可查看来源及锁定字段，冲突审核页可接受或拒绝差异。手动修改自动锁定；历史未追踪资料保守保护。仅合并同一命名空间和编号下的基础字段，不进行标题猜测或人物匹配。

## 文档

- [架构设计](docs/architecture/overview.md)
- [开发路线图](docs/ROADMAP.md)
- [开发规范](AGENTS.md)
- [插件接口设计](docs/plugins/contract.md)
- [来源配置接口](docs/plugins/source-profiles.md)
- [任务引擎](docs/architecture/task-engine.md)
- [定时与增量同步](docs/architecture/scheduler.md)
- [字段合并规则](docs/architecture/metadata-merge.md)
- [安全边界](docs/SECURITY.md)
- [部署与验证](docs/deployment/local.md)
- [数据库设计](docs/database/catalog-v1.md)
- [资料 API](docs/development/catalog-api.md)
- [开发日志](docs/devlog/v0.4.2.md)
- [版本记录](CHANGELOG.md)

本仓库当前为私人开发项目；暂不授予第三方代码再发布许可。所有接入资料须具备合法使用权。
