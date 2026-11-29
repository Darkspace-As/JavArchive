# 私有访问（未完成真实部署验收）

默认 Compose 只绑定 127.0.0.1，localhost HTTP。最简单的远程管理方式是在受信任电脑上使用现有 SSH 服务的本地端口转发，仍访问本机 localhost 地址。手机 PWA 需要受信任的私有 HTTPS 域名和网络。

如已有受控 VPN/私网与可信 TLS 反向代理，可在 .env 显式设置 APP_PRIVATE_HOSTS=实际私有域名（多个逗号分隔）和 APP_SECURE_COOKIE=true。反向代理须保留原始 Host，终止可信 HTTPS，转发至服务器 loopback:8080，限制仅授权私网设备，不开放公网、不直接发布 API 或 DB。不支持通配 Host。Secure Cookie 开启后使用 HTTPS 浏览器访问；本机 HTTP 登录将不再持久保持会话。没有自动 TLS 签发、VPN 部署或云端公开发布。启用前验证 Host、Cookie、CSRF、会话撤销、访问控制与手机证书信任。不要仅依据域名认为访问已私有化。

当前仅实现配置及说明，未在用户服务器实施。真实网站接入仍需要单独核实授权及网络隔离；内置离线插件保持原样。
