# JavArchive

> Independent, self-hosted, extensible metadata catalog.

JavArchive 是独立、自托管、可扩展的影片资料数据库与个人资料管理平台，不依赖本地媒体文件。

**当前版本：v0.8.0（系统强化与安全，待运行验收）**。新增本地数据库备份、校验及独立恢复、安全事件、会话撤销、服务心跳、插件资源限制及私有 HTTPS 配置。真实在线来源尚未接入。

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

## 任务与数据质量

后台任务中心显示状态及脱敏执行日志，超时和数据库操作异常有限自动重试；失败或取消任务可按当前来源配置重新提交。执行中的事务不能强制中断。质量中心检查缺失字段、重复编号候选、冲突和来源成功率；批量审核仍逐条校验。

## 高级搜索

作品资料库支持编号、名称、说明、人员及标签检索，关联、日期、时长、缺失字段组合筛选，多种排序与发行日期浏览。全文使用 PostgreSQL simple 分词；中日文推荐子串搜索。历史默认不记录，筛选收藏由用户主动保存到本机浏览器，可清除。

## 个人空间

作品详情可保存收藏、1–10 分评分、观看状态、笔记与个人标签；个人空间浏览收藏、创建收藏夹、关注已有人员/制作商/系列、查看个人统计及历史，并主动导出 JSON。个人数据与来源资料分离；归档作品保留个人记录。当前为单管理员工作区，非多用户隔离。导出不是完整数据库备份，暂不支持自动导入个人快照。

## 移动端与 PWA

支持桌面侧栏、手机底部导航、主题及中英日语言偏好。语言覆盖导航、首页、登录、设置、公共状态和部分资料列表；复杂业务表单仍以中文为主。PWA 在 HTTPS 或 localhost 安全上下文下可安装；iPhone/iPad 使用 Safari 分享菜单添加到主屏幕。当前仍为本机部署，不自动开放局域网或公网访问。离线仅提示重新连接，不缓存私人资料或 API。

## 备份与安全

服务器执行 `python scripts/backup.py create` 创建数据库备份；`python scripts/backup.py verify <备份目录>` 校验；`restore-new` 仅还原至新数据库，不覆盖现有资料。可主动运行 `python scripts/backup.py loop --hours 24` 定期备份（需要持续运行的宿主进程）。网页系统安全中心查看会话、心跳及登录审计。默认仅本机访问，私有 HTTPS 配置见部署文档；禁止直接公开部署。

## 文档

- [架构设计](docs/architecture/overview.md)
- [开发路线图](docs/ROADMAP.md)
- [开发规范](AGENTS.md)
- [插件接口设计](docs/plugins/contract.md)
- [来源配置接口](docs/plugins/source-profiles.md)
- [任务引擎](docs/architecture/task-engine.md)
- [定时与增量同步](docs/architecture/scheduler.md)
- [字段合并规则](docs/architecture/metadata-merge.md)
- [任务可靠性与质量检查](docs/architecture/task-reliability.md)
- [安全边界](docs/SECURITY.md)
- [部署与验证](docs/deployment/local.md)
- [数据库设计](docs/database/catalog-v1.md)
- [资料 API](docs/development/catalog-api.md)
- [检索架构](docs/architecture/search.md)
- [个人资料架构](docs/architecture/personal.md)
- [移动端与 PWA](docs/architecture/mobile-pwa.md)
- [备份恢复](docs/deployment/backup.md)
- [私有访问](docs/deployment/private-access.md)
- [运行验收记录](docs/development/acceptance-v0.5.0.md)
- [开发日志](docs/devlog/v0.8.0.md)
- [版本记录](CHANGELOG.md)

本仓库当前为私人开发项目；暂不授予第三方代码再发布许可。所有接入资料须具备合法使用权。
