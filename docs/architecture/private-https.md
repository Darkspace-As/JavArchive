# ADR — RC.8 私有 HTTPS 与镜像交付

采用可选独立 Nginx TLS 终止网关，沿用内层 web 与 API 同源代理和数据库认证。默认 Compose 无变化。选择管理员已有的私网/VPN 与证书，避免自动公网暴露、DNS、CA 签发和远程凭证依赖。覆盖文件取消普通 HTTP 端口发布，精确 DNS/Host、TLS1.2/1.3、Secure Cookie。预检限制 IPv4 绑定和验证证书/密钥，不能确认网络边界；生产必须核对 ACL、Docker 防火墙和设备证书信任。离线 runner 保持无网络。

镜像以私有仓库手动工作流生成 amd64 归档，不写注册表，先要求精确 commit CI success。可选镜像覆盖统一后端角色版本，保持数据卷、认证及迁移行为。真实 GHCR、ARM64、私网设备尚未验收。CI 新增独立 TLS 环境及本地预构建镜像启动验证；不触碰生产库。
