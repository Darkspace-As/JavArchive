# JavArchive

> Independent, self-hosted, extensible metadata catalog.

JavArchive 是独立、自托管、可扩展的影片资料数据库与个人资料管理平台，不依赖本地媒体文件。

**当前版本：v0.3.0（插件系统，待运行验收）**。已有登录、资料库、基础搜索、导入导出；新增独立插件 SDK、插件中心、配置、预览、导入及执行历史。自动在线采集、调度与多来源合并仍待开发。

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

## 文档

- [架构设计](docs/architecture/overview.md)
- [开发路线图](docs/ROADMAP.md)
- [开发规范](AGENTS.md)
- [插件接口设计](docs/plugins/contract.md)
- [安全边界](docs/SECURITY.md)
- [部署与验证](docs/deployment/local.md)
- [数据库设计](docs/database/catalog-v1.md)
- [资料 API](docs/development/catalog-api.md)
- [开发日志](docs/devlog/v0.3.0.md)
- [版本记录](CHANGELOG.md)

本仓库当前为私人开发项目；暂不授予第三方代码再发布许可。所有接入资料须具备合法使用权。
