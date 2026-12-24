# 私有访问（未完成真实部署验收）

若没有现成私网和证书，可先按[手机 Web 预览](phone-preview.md)搭建独立测试环境。

默认 Compose 只绑定 127.0.0.1，localhost HTTP。最简单的远程管理方式是在受信任电脑上使用现有 SSH 服务的本地端口转发，仍访问本机 localhost 地址。手机 PWA 需要受信任的私有 HTTPS 域名和网络。

如已有受控 VPN/私网与可信 TLS 反向代理，可在 .env 显式设置 APP_PRIVATE_HOSTS=实际私有域名（多个逗号分隔）和 APP_SECURE_COOKIE=true。反向代理须保留原始 Host，终止可信 HTTPS，转发至服务器 loopback:8080，限制仅授权私网设备，不开放公网、不直接发布 API 或 DB。不支持通配 Host。Secure Cookie 开启后使用 HTTPS 浏览器访问；本机 HTTP 登录将不再持久保持会话。没有自动 TLS 签发、VPN 部署或云端公开发布。启用前验证 Host、Cookie、CSRF、会话撤销、访问控制与手机证书信任。不要仅依据域名认为访问已私有化。

第二轮已在[隔离 Docker 栈](../development/docker-assurance.md)实测网关，未在用户服务器实施。真实网站接入仍需要单独核实授权及网络隔离；内置离线插件保持原样。

## RC.8：内置可选私有 HTTPS 网关

要求 Docker Compose >=2.24.4、OpenSSL、已经授权的 LAN/VPN 和设备可解析的私有 DNS 名。默认本机模式不变；本方案不建立 VPN，也不自动签发证书。不应配置公网路由、路由器端口转发或公开 Tunnel。

1. 在宿主机仓库之外准备可信 TLS 证书链 cert.pem 与不带口令的 key.pem，私钥权限0600；不要提交 Git 或复制进镜像。使用受控 VPN 提供的证书或自有可信 CA，确保证书 SAN 匹配私有 DNS；iPhone/iPad 需信任相应 CA。不要关闭浏览器证书验证。
2. 在同一 shell 设置以下变量（域名和路径是示例，需替换；默认仅回环）：

```sh
export PRIVATE_TLS_HOST=archive.example.test
export PRIVATE_TLS_BIND=127.0.0.1
export PRIVATE_TLS_PORT=8443
export PRIVATE_TLS_DIR=/absolute/private/tls
python scripts/private_access.py
```

预检检查精确 DNS 名、明确 IPv4（loopback/RFC1918/CGNAT）、端口、证书有效期至少一天、匹配主机和密钥及 Compose 配置。不验证 DNS、证书链信任、实际接口归属或 VPN ACL；通过不代表已部署。预检不输出密钥，不改配置。禁止直接跳过预检运行覆盖文件。需要跨设备时将 PRIVATE_TLS_BIND 改成服务器已存在的专用 VPN IPv4 或受控 LAN IPv4，核对客户端解析和防火墙，仅允许授权设备访问指定端口。非公开 IP 不是访问控制，需实际 ACL/防火墙；Docker 的端口规则可能绕过普通宿主机防火墙，应核对 Docker 转发规则。禁止绑定 0.0.0.0 或公网地址。

3. 备份数据库、暂停调度并等活动任务完成后，在明确批准的服务器运行：

```sh
docker compose -f compose.yaml -f compose.private-https.yaml up --build -d --wait
```

覆盖配置取消 web 的宿主机 HTTP 端口发布，只发布 HTTPS 网关；API、数据库不发布端口。强制 APP_SECURE_COOKIE=true、精确 APP_PRIVATE_HOSTS，网关只接受登记 Host/TLS，清除转发头并使用原 Host。浏览器访问 https://实际域名:8443（若选择443则省略端口），使用原管理员登录；同一数据库但设备各自登录，浏览器语言及本机筛选偏好不跨设备同步。现有会话策略可能使旧设备重新登录；不要承诺多用户隔离。PWA 仍不缓存私人数据。

4. 验收：检查证书可信、未认证 API 401、错误 Host 拒绝、跨源和 HTTP Origin 写入拒绝、Secure/HttpOnly/SameSite Cookie、注销后401、HTTP 8080 不再发布、手机/平板实际登录及查看合成资料；确认未授权网络不可达。新版 CI 使用临时自签证书且仅回环，以显式信任证书测试，不使用 -k。实际设备与私网 ACL 仍需管理员验收。

恢复本机模式：先用原覆盖组合停止并移除 HTTPS 网关（不使用 -v），再以 base Compose 重建 web/API，确保 .env 的 APP_PRIVATE_HOSTS 为空、APP_SECURE_COOKIE=false。确认端口仅回环。保留数据库卷。Cloudflare Tunnel 暂不启用；如果未来确实需要，应先独立审查私有路由、身份策略及授权，不能把应用直接发布到公网。
