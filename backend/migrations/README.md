# 数据库迁移
在 backend 目录运行 alembic upgrade head。Compose 启动时先运行独立迁移服务。0001_catalog 建立核心目录表。禁止生产环境使用 create_all 或擅自降级；升级前备份。