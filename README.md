<div align="center">

# JavArchive

**Independent · Self-hosted · Extensible**

独立、自托管、可扩展的资料数据库与个人管理工作区。

`v1.0.0-rc.2` · Release candidate · Private project

[安装部署](docs/deployment/local.md) · [使用指南](docs/guide/user-guide.md) · [发布验收](docs/development/release-acceptance.md) · [更新记录](CHANGELOG.md)

</div>

## 项目介绍

JavArchive 将结构化资料、检索、插件、任务调度和私人记录集中在同一工作区。无需依赖本地媒体文件。默认单管理员、仅本机访问。

**当前状态：发布候选版本，不是正式稳定版。** RC.1 已通过 GitHub Actions 完整构建、隔离 Compose 运行、PostgreSQL 新库迁移与恢复演练；RC.2 新增检查待运行。真实设备、私有 HTTPS、授权在线来源仍需验收。现有来源仅支持可信离线插件及手动授权数据导入，尚不能自动从指定在线站点采集。不要将架构存在等同于网站接通。

## 功能

| 模块 | 功能 |
|---|---|
| 资料库 | 作品与关联字典、JSON/CSV 导入导出、归档和修改历史 |
| 搜索 | 编号、标题、说明、人员标签、多条件筛选、排序与发行日历 |
| 个人空间 | 收藏、收藏夹、评分、笔记、标签、观看状态、关注 |
| 插件 | 可信本地 SDK、配置、预览、显式导入 |
| 数据采集 | 持久化任务、定时计划、增量游标、字段合并及冲突审核（离线来源） |
| 数据质量 | 缺失字段、重复候选、来源任务统计、失败重试 |
| 界面 | 响应式布局、主题、PWA 安装支持、部分中英日翻译 |
| 安全运维 | 会话、心跳、登录审计、主机数据库备份与独立恢复 |

## 快速开始

前提：Git、Docker Engine 与 Docker Compose v2。使用仓库当前代码构建；不提供未经验证的公开镜像。

```sh
git clone https://github.com/Darkspace-As/JavArchive.git
cd JavArchive
cp .env.example .env
# 设置独立随机数据库密码及管理员密码（至少16位，推荐24位以上）
docker compose config --quiet
docker compose up --build -d
docker compose ps
curl -f http://127.0.0.1:8080/api/v1/health
```

在同一台电脑浏览器打开 http://127.0.0.1:8080，使用 .env 中的管理员账号登录。私有仓库 clone 需要已授权的 GitHub 登录。默认仅监听 loopback，不开放公网。停止使用 `docker compose down`，不要使用 `-v` 删除数据库卷。

## 数据来源与自动更新

内置 Synthetic catalog 是合成测试插件，不是真实网络来源。JSON importer、CSV/JSON 导入可接收合法持有的结构化资料。离线来源启用后可以配置任务和固定间隔计划；定时计划默认关闭，合并默认仅补全，手工修改字段自动锁定。真实在线来源必须单独确认目标、字段许可、访问方式和隔离后实现及验收；当前不提供任意 URL 抓取或限制绕过。

## 备份与升级

```sh
python scripts/backup.py create
python scripts/backup.py verify backups/<实际目录>
```

备份含私人资料，需安全保存。恢复只创建新数据库，不自动覆盖或切换。升级前停止调度与写入，检查备份及迁移。参见 [备份恢复](docs/deployment/backup.md) 和 [升级检查](docs/deployment/local.md)。

## 技术架构

Python 3.12 · FastAPI · SQLAlchemy · PostgreSQL 16 · React 19 · TypeScript · Vite · Docker Compose

```text
JavArchive/
├── backend/                 API、业务模块、迁移、测试
├── frontend/                Web 与 PWA
├── packages/plugin-sdk/     插件契约
├── plugins/official/        内置可信插件
├── scripts/                 备份、检查和 CI
├── docs/                    架构、部署、指南、开发日志
└── compose.yaml             本机服务编排
```

## 文档索引

| 文档 | 内容 |
|---|---|
| [使用指南](docs/guide/user-guide.md) | 首次登录、资料导入、搜索和个人空间 |
| [部署](docs/deployment/local.md) | 本地启动、升级和验收 |
| [私有访问](docs/deployment/private-access.md) | 受控 HTTPS 与设备访问 |
| [备份](docs/deployment/backup.md) | 定时备份、校验、独立恢复 |
| [安全](docs/SECURITY.md) | 权限与风险边界 |
| [架构](docs/architecture/overview.md) | 组件与职责 |
| [插件契约](docs/plugins/contract.md) | SDK 扩展 |
| [发布验收](docs/development/release-acceptance.md) | 真实测试结果、发布阻塞项 |
| [完善专项计划](docs/development/stabilization-roadmap.md) | RC.2–RC.9 开发与放行标准 |
| [路线图](docs/ROADMAP.md) | 版本目标与验收 |
| [开发日志](docs/devlog/) | 每阶段独立记录 |
| [更新记录](CHANGELOG.md) | 版本变更 |

## 发布与使用边界

CI 包含后端、前端、Compose 与恢复演练。仅当相关作业通过时，候选源码打包作业才运行；这仍不等于正式发布。正式稳定版需完成发布验收清单，未自动创建 GitHub Release 或上传公开镜像。

本仓库为私人开发项目，暂不授予第三方再发布许可。仅处理合法授权资料；不提供媒体下载或访问限制绕过功能。
