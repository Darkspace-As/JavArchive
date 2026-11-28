# 本地运行与验收

1. 安装 Docker 与 Compose v2。
2. 复制 .env.example 为 .env，设置随机密码。
3. docker compose config --quiet
4. docker compose up --build -d
5. docker compose ps
6. curl -f http://127.0.0.1:8080/api/v1/health
7. 打开网页，确认数据库与 API 状态。
8. docker compose stop db，确认健康接口返回 503；docker compose start db，确认恢复。
9. docker compose down 保留数据；不要使用 -v，除非明确需要删除数据库。

当前未设置身份认证，不允许公网访问。CI 应验证单元测试、前端构建、Compose 与真实数据库连通性。依赖直接版本已固定；传递依赖锁文件待实际安装后生成。

## v0.1.0
升级前备份数据库。Compose 会先运行 migrate 服务；该容器成功退出是正常状态。查看 docker compose logs migrate 确认迁移。打开 /api/docs 使用资料接口。CI 冒烟脚本只允许在独立测试库运行。禁止在个人库执行 CI 脚本或 down -v。
