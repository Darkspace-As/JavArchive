# 在一次性环境复核设备 API

[实测输出](../devlog/evidence/docker-round2.txt) · [手机私有网络配置](../deployment/private-access.md)

本轮在 Windows 上的 WSL2 Ubuntu 24.04 中运行独立 Linux Docker Engine、独立存储和网络命名空间。Docker Desktop 未提供可用引擎。测试网络内的 archive.test 只解析到 127.0.0.1，临时证书仅在测试进程信任。手机无法使用这个地址。未变更宿主防火墙、用户信任库或开放公网服务。

## 复核流程

仅用于空白测试环境。以下操作会向 TVmaze 发出公开检索，在测试库中写资料、令一个测试会话过期，停止并重启整个测试项目，另建独立恢复库。不要在已有服务或个人数据上运行。

1. 使用独立 Docker Engine，项目名以 javarchive-ci- 开头，POSTGRES_DB 以 _ci_test 结尾，默认 POSTGRES_USER=javarchive 和 ADMIN_USERNAME=admin。设置随机临时 POSTGRES_PASSWORD、ADMIN_PASSWORD，导出 JAVARCHIVE_CI_SMOKE=1。测试 DNS 将 archive.test 仅映射到 127.0.0.1。准备 SAN 含 archive.test 的测试证书和私钥，按私有网络文档设置 PRIVATE_TLS_DIR，PRIVATE_TLS_BIND=127.0.0.1、PRIVATE_TLS_HOST=archive.test、PRIVATE_TLS_PORT=56456。设备生产网络不要套用该测试配置。
2. 按 README 安装后端开发环境，执行以下命令。live_tvmaze.py 的 Docker 模式只提交任务并轮询，不在测试进程中执行任务。

```sh
python scripts/private_access.py
docker compose -f compose.yaml -f compose.private-https.yaml up --build -d --wait --wait-timeout 180
python scripts/ci/upgrade_smoke.py
export JAVARCHIVE_COMPOSE_TLS=1 JAVARCHIVE_LIVE_TVMAZE=1
(cd backend && PYTHONPATH=. python tests/live_tvmaze.py)
```

3. 等待至少 15 秒，在测试进程信任测试证书的环境中运行以下命令。Swift 需已安装 SQLite 开发头和 Swift 5.10+。独立 HTTPS 检查结束后，恢复脚本会比较每部作品、个人记录、观看记录和版本的完整行。后者使用临时 pg_dump，并保留新恢复库。

```sh
(cd apps/ios && JAVARCHIVE_IOS_TEST=1 swift test --filter ServerTests.testDisposableServer)
python scripts/ci/online_restore.py
```

4. 另在不信任临时 CA 的测试进程运行 JA_FAILURE=untrusted swift test --filter ServerTests.testUnavailableTestGateway。再在独立断网命名空间运行相同命令并设置 JA_FAILURE=disconnected。仅使用固定的合成登录内容，验证客户端拒绝不可用连接。

线上共享的冲突测试包括两个原生 API 会话和一个显式 Origin 与 Cookie 的 URLSession。没有操作实体设备或浏览器 UI。过期由隔离库调整测试会话有效期后实际请求 /auth/me 验证。
