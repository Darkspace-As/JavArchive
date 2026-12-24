# 2026-12-24 · Windows 手机试用部署

继承 `64b9663` 的应用和迁移。安装专用 WSL 2 实例，未更改现有 Docker Desktop 配置，未使用其旧卷。原 Desktop 套接字问题仍独立存在。

- Ubuntu 24.04.3，Docker Engine 29.10.2，Compose 5.8.1，Tailscale 1.106.6。源自上一轮构建的 Web、API 和 PostgreSQL 镜像通过 Docker save/load 搬运。镜像包传输前后 SHA-256 一致。容器内 app 和 migrations 文件逐项比对本次部署的源码。
- 迁移退出 0，数据库修订为 `0014_personal_viewings`。Web、数据库、API、Worker、Scheduler、离线插件执行器共 6 个容器运行。仅 Web 发布至回环接口，Windows 和 Linux 均验证健康响应，数据库已连接。
- 真实本机 HTTP 代理测试使用预期的私网 Host 和 HTTPS Origin。首页及 manifest 200，异常 Host 400，未登录 401，HTTP Origin 写入 403。两个独立会话登录均 200，Secure、HttpOnly、SameSite=Strict 通过，读取作品均 200，后台进程心跳正常。两次退出 204，旧会话均 401。通过桌面控制命令停止并启动后重复验证，凭据和绑定文件摘要一致。
- Windows 桌面入口已启动，二维码渲染用测试域名检查，管理员口令不进入二维码。运维测试 50 项通过，含设备和账号绑定、拒绝冲突路由、缺少授权时不转发、口令和状态分离。
- 实际 Tailscale 节点登录和 MagicDNS 已确认。Serve 返回需要私网所有者授权，未将模拟请求头测试算作 TLS 或手机验证。待确认 HTTPS 和两台 Apple 设备登录。未发布公网入口，未在 Git 保存具体设备域名、账号、口令、令牌或节点 ID。

[操作说明](../deployment/phone-preview.md) · [当前验收表](../development/current-acceptance.md)

## 私网授权后复测

- 用户已确认 HTTPS。前台转发配置指向预期的回环 Web 端口，无 Funnel。首次 ACME 下单遇到 404，随后使用 Tailscale 官方客户端重新申请，签发成功。实际证书域名匹配。入口现在只有在经 tailscale nc 连回本节点 8443、系统信任链和域名验证通过、API 报告数据库已连接后才显示就绪。失败期间保留转发并延迟重试。
- 在该节点使用 Python 默认 TLS 上下文，通过 Tailscale 的真实 HTTPS 入口协商 TLS 1.3。首页、manifest、健康均 200。未登录 401，两个独立会话登录均 200，Cookie 安全属性通过，作品查询均 200 且返回一致，退出均 204，原 Cookie 各自再次查询身份均 401。未向个人库写入测试作品。
- 新增证书失败、重试及就绪撤销回归。运维合计 52 项通过，Ruff 与发行静态检查通过。手机、平板、跨设备编辑及刷新仍待实测。没有将节点自身连接计为第二台设备。
