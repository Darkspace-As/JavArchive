<div align="center">

# JavArchive

**Independent · Self-hosted · Extensible**

面向成年用户的私有成人影视作品番号资料归档、检索与个人记录工作区。

`v1.0.0-rc.9` · Release candidate · Private project

[安装部署](docs/deployment/local.md) · [使用指南](docs/guide/user-guide.md) · [发布验收](docs/development/release-acceptance.md) · [更新记录](CHANGELOG.md)

</div>

## 原生应用与 Web

iPhone 和 iPad 是日常查询、收藏、评分和记录入口。首次使用可直接在本机建库，或登录私有 JavArchive 服务器。Web 负责资料管理、批量导入、来源配置、冲突审核和运维。连接模式与本机库分开存储。

- [没有 Mac 时从手机试用 Web](docs/deployment/phone-preview.md)
- [当前验收](docs/development/current-acceptance.md) · [设备测试版安装](docs/development/device-beta.md)
- [iOS 安装、备份与恢复](apps/ios/README.md)
- [真实来源接入与配置](docs/plugins/sources-live.md)
- [本轮验证结果](docs/devlog/round-two.md)

当前为开发候选。Apple SDK 构建、真实设备和 JavDB 授权尚待验收。Connect 旧仓库未取回，保留其历史与安装数据。未发布 IPA、稳定版或公网服务。

## 正式发布验收

以 [当前发布验收清单](docs/development/release-acceptance.md) 为准；源码候选产物不等于稳定 Release。没有自动发布镜像、部署服务器或正式 tag。

## 功能

| 模块 | 功能 |
|---|---|
| 资料库 | 作品与关联字典、JSON/CSV 导入导出、归档和修改历史 |
| 搜索 | 编号、标题、说明、别名、多条件筛选、模糊检索、相关性排序、建议与发行日历 |
| 资料增强 | 独立作品／人员／制作商别名，多语言名称，管理员导入的私有封面 |
| 个人空间 | 收藏、收藏夹、评分、笔记、标签、观看状态、关注 |
| 插件 | 可信本地 SDK、配置、预览、显式导入 |
| 数据采集 | 持久化任务、定时计划、增量游标、字段合并及冲突审核（离线及服务器批准的 JSON 来源） |
| 数据质量 | 缺失字段、重复候选、来源任务统计、失败重试 |
| 界面 | 响应式布局、主题、PWA 安装支持、扩展中英日界面翻译（动态提示仍有遗漏） |
| 安全运维 | 会话、心跳、登录审计、主机数据库备份与独立恢复 |

## 快速开始

前提：Git、Docker Engine 与 Docker Compose v2。使用仓库当前代码构建；不提供未经验证的公开镜像。

```sh
git clone -b feat/codex-usable-app https://github.com/Darkspace-As/JavArchive.git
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

内置 Synthetic catalog 是合成测试插件，不是真实网络来源。JSON importer、CSV/JSON 导入可接收合法持有的结构化资料。离线来源和经过服务器登记、明确授权的 JSON 来源可配置任务与固定间隔计划。在线来源每次读取一页（最多100条），成功后推进游标；默认关闭。不支持任意 URL、HTML 抓取、网站登录或绕过访问限制。参见 [授权 JSON 来源接入](docs/plugins/authorized-json-feed.md)。另有默认关闭的 TVmaze 适配器，已通过片名查询、指定编号入库、补全与重复刷新。按[来源清单](docs/plugins/sources-live.md)启用。

## 插件安全

离线插件使用独立无网络执行容器；第三方发行包须服务器审核安装，并在插件中心审批当前版本后启用。安装包仍为可信代码，发现阶段并非沙箱。在线内置来源使用既有受控进程。见 [插件管理](docs/plugins/operations.md)。

## 资料增强

见 [别名、封面与搜索](docs/architecture/enrichment.md)。私人封面仅接收管理员上传的授权非露骨 JPEG/PNG，服务器重新编码并保存在数据库；不抓取外部图片，不离线缓存。

## 私有跨设备访问

默认仅本机 HTTP。可选 HTTPS profile 使用管理员提供的证书、明确的私网监听地址、Secure Cookie 及原有认证；预检通过后由管理员部署。镜像归档仅手动构建，不自动发布或开放公网。详见 [私有访问](docs/deployment/private-access.md) 与 [镜像部署](docs/deployment/images.md)。

## 备份与升级

RC.6 支持宿主机 GnuPG 加密备份、只读状态报告、显式保留策略和本地版本升级预检。生产切换与回滚仍由管理员确认，见 [运维升级](docs/deployment/upgrade.md)。

```sh
python scripts/backup.py create
python scripts/backup.py verify backups/<实际目录>
```

备份含私人资料，需安全保存。恢复只创建新数据库，不自动覆盖或切换。升级前停止调度与写入，检查备份及迁移。参见 [备份恢复](docs/deployment/backup.md) 和 [升级检查](docs/deployment/local.md)。

## 技术架构

Python 3.12 · FastAPI · SQLAlchemy · PostgreSQL 16 · React 19 · TypeScript · Vite · Docker Compose

```text
JavArchive/
├── apps/ios/                SwiftUI 应用与 SQLite 核心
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
