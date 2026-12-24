# 可用性开发记录 · 2026-12-24

## 基线和升级

远端 integration/unified-archive = 0f183dea2c9457e4e68e183ca749e02dca8e766c，存在 apps/ios。本分支从这里新建。Connect 远端未找到，主库所有可见分支和本机 Documents、Downloads、Desktop 按项目名查找未发现快照。未删除旧项目。
[旧 CI](https://github.com/Darkspace-As/JavArchive/actions/runs/51567758711) 的 backend、dependency-audit 检查注释指向付款失败或支出上限，未启动，日志不存在。保留审计和原有门槛，提交 npm 锁并增加 Apple SDK 模拟器编译门槛。

- Windows 11 无 Apple SDK。Python 3.13 安装、pip check、ruff、release_check 通过。Windows 后端 54 过 16 失败，运维 35 过 8 失败，涉及 POSIX 子进程、Unix socket 与文件权限。WSL Ubuntu 24.04 的 Python 3.12 全量后端 70、运维 43 通过。Swift 6.1.2 Linux 原有 6 项通过。
- Node 24 安装及 npm ci、11 项测试、生产构建通过，npm 审计 0。Docker Desktop 未就绪，独立 PostgreSQL 16.10、Uvicorn、Vite 代理启动，首页及健康检查 200，未知账号 401，管理员登录和读库 200，注销 204，随后 /me 401。
- 在新库升至 0013 后写入合成作品、编号、收藏、8 分、笔记。升至 0014 并再次 upgrade head，核对作品、收藏、评分、笔记。pg_dump -Fc 后 pg_restore --exit-on-error 到独立新库，再查一致。Compose 的升级脚本也增加个人记录断言。生产数据未操作。未验收 Docker、签名或实机。
