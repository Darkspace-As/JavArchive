# JavArchive

> Independent, self-hosted, extensible metadata catalog.

JavArchive 是独立、自托管、可扩展的影片资料数据库与个人资料管理平台，不依赖本地媒体文件。

**当前版本：v0.0.1（工程初始化）**。本阶段仅提供基础运行环境、健康检查及前端状态页，不包含实际资料采集、搜索或完整插件运行时。

## 技术栈

Python 3.12 · FastAPI · SQLAlchemy · PostgreSQL 16 · React 19 · TypeScript · Vite · Docker Compose

## 本地启动

前提：Docker Engine 与 Docker Compose v2。

```sh
cp .env.example .env
# 编辑 .env，替换数据库密码（至少 24 位随机字母数字）
docker compose up --build -d
docker compose ps
curl -f http://127.0.0.1:8080/api/v1/health
```

浏览器打开 http://127.0.0.1:8080。API 和数据库不直接暴露宿主机端口；网页默认只绑定本机。当前没有用户认证，禁止直接发布到公网。

停止：`docker compose down`（保留数据库卷）。

## 文档

- [架构设计](docs/architecture/overview.md)
- [开发路线图](docs/ROADMAP.md)
- [开发规范](AGENTS.md)
- [插件接口设计](docs/plugins/contract.md)
- [安全边界](docs/SECURITY.md)
- [部署与验证](docs/deployment/local.md)
- [开发日志](docs/devlog/v0.0.1.md)
- [版本记录](CHANGELOG.md)

本仓库当前为私人开发项目；暂不授予第三方代码再发布许可。所有接入资料须具备合法使用权。
