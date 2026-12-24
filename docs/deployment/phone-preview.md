# 在 iPhone 和 iPad 先试用 Web

无需 Mac。电脑负责运行服务，手机用 Safari 访问。SwiftUI 原生测试版仍需 Apple 构建和签名，详见[设备安装](../development/device-beta.md)。本页介绍可选的 Tailscale 方案。若已有受控私网和证书，优先使用[原 HTTPS 网关](private-access.md)。不要同时为同一个项目启用两种入口。

## 已配置 Windows 专用节点的用户

1. 双击桌面「JavArchive 手机试用」。首次使用会检查 Docker、数据库和私网状态。电脑重启后重新打开此入口，等待服务启动。无需启动 Docker Desktop。关闭面板后后台继续工作，电脑需保持开机、联网且未休眠。
2. 按面板提示登录个人 Tailscale 账号，只批准自己的设备。若提示「等待 HTTPS 授权」，点「授权私网 HTTPS」进入 Tailscale 的确认页，确认启用 Serve 及证书。也可在 [DNS 管理](https://login.tailscale.com/admin/dns) 确认 MagicDNS 和 HTTPS Certificates 已开启。签发的设备域名会进入公开证书透明度记录。仅限受控私网，检查该私网的成员和访问策略。不要启用公网 Funnel。
3. 在 iPhone 和 iPad 安装 [Tailscale](https://tailscale.com/download/ios)，登录同一账号，允许添加 VPN 并打开连接。面板出现二维码后，用系统相机扫码，在 Safari 打开。二维码仅含 HTTPS 网址。首次签发证书可能需要稍等。遇到证书警告请先停止登录。
4. 填写账号 `admin`，点电脑面板「显示口令」查看随机试用口令，30 秒后自动隐藏。请勿发送口令或截图。两台设备访问同一套服务器资料。可在 Safari 里点「分享」→「添加到主屏幕」。这是 Web 试用入口，不能导入原生日记备份。
5. 需要停用时点「停止服务」。应用和转发会停止，Tailscale 节点仍在线，资料卷保留。重开面板或点「启动服务」可以重新启动。不要删除 WSL 发行版、数据库卷或私有配置。不要把它和下面的通用方案一起运行。

安装、恢复和核查命令见[专用节点说明](windows-preview.md)。节点和账号绑定变化后暂停转发，切换时请先备份。

## 在其他电脑上手动启动

1. 在安装了 Python 3.12+ 的电脑上启动 Linux 容器引擎和 Docker Compose 2.24.4+，在终端检查 `docker version` 是否有 Server 一栏。Windows Docker Desktop 若仍卡在套接字启动错误，先保留原数据并用 Docker Desktop 的 Troubleshoot 收集诊断，或在独立 Linux 电脑运行。不要执行工厂重置或删除应用数据。开发用 WSL 测试环境已停止，不能将它的 archive.test 地址填入手机。
2. 如选择此方案，在电脑和两台设备安装 [Tailscale](https://tailscale.com/download)，登录自己的专用私网，确认仅授权设备能访问电脑的 TCP 8443。使用不含个人信息的设备名，在管理后台启用 MagicDNS 和 [HTTPS 证书](https://tailscale.com/docs/how-to/set-up-https-certificates)。证书透明度日志会公开完整设备域名。使用 [Serve 私网代理](https://tailscale.com/docs/features/tailscale-serve)，不要启用公开 Funnel。
3. 在电脑获取 PR #2 的分支源码并进入仓库根目录。以下命令在电脑执行，Windows 可用 PowerShell。脚本依赖本机 Docker 和 tailscale 命令。它拒绝远程 Docker、非运行状态、异常域名和已有 Serve/Funnel 配置，避免改写现有路由。

```sh
python scripts/phone_preview.py config
python scripts/phone_preview.py check
python scripts/phone_preview.py start
```

第一条只检验 Compose 文件。第二条检查本机和私网状态，不启动服务。第三条交互输入两次管理员测试口令（至少 16 字符），使用独立 Compose 项目 javarchive-phone-preview、独立卷及随机数据库口令，等待服务启动，然后在前台执行 Serve。仅在受控电脑测试，先不要写入真实私人资料。电脑需保持运行和联网。

数据库凭据在本地 .env.phone-preview，已排除出 Git 和 Docker 构建。妥善保管此文件，迁移时与数据库备份分开保护。原卷存在而口令丢失时脚本会停止，不会用新密码重建。管理员口令由每次启动输入，容器环境对主机管理员可见，避免共享 Docker 检查结果。后续使用相同口令。

## 两台设备验证

- 在 iPhone Safari 打开终端显示的 https 私网地址（端口 8443），确认无证书警告。使用 admin 和刚才的测试口令登录。为方便访问可添加到主屏幕。
- 在 Web 录入合成资料，或在 Web 配置 [TVmaze](../plugins/sources-live.md) 做真实联网测试。iPad 在同一私网打开相同地址，分别登录。iPhone 修改评分或笔记，iPad 刷新核对。再用旧页面编辑，确认不会静默覆盖另一台设备的更新。
- Apple 构建就绪后可在原生设置中输入同一根地址，先点「检查连接」，登录后查看数据库、任务及调度心跳。详情下拉刷新个人记录。不要输入 JavDB 的账号密码。
- 访问失败请检查电脑休眠、私网连接和 ACL、证书、代理是否保留 Host 及端口。不要绕过证书验证或把 HTTP 端口绑定到所有网卡。

## 停止

在启动终端按 Ctrl+C 停止前台代理，用 `tailscale serve status` 核对。然后执行 `python scripts/phone_preview.py stop`，保留数据卷。不要使用 down -v。

## 已测范围

独立 Docker 栈实际验证了 127.0.0.1:18088、HTML、健康、错误 Host 拒绝、HTTP Origin 拒绝、代理 HTTPS Origin 登录及 Secure Cookie。该测试模拟可信代理转发的请求头。另一个使用 Nginx 私有 TLS 网关的完整栈验证了真实 HTTPS 和两会话共享。专用 WSL 节点已安装 Docker Engine 和 Tailscale，实测结果见[验收表](../development/current-acceptance.md)。
