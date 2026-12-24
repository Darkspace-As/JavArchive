# Windows 电脑上的独立试用节点

日常使用请看[手机试用](phone-preview.md)。以下记录专用 WSL 2 的运行方式，供维护和恢复用。该配置仅供个人网络测试，正式版的审计、签名和验收门槛仍然适用。

## 位置和边界

- Windows 快捷方式「JavArchive 手机试用」打开 `%LOCALAPPDATA%\JavArchive\JavArchive.pyw`。使用 Python 3.13、Tk 和独立安装的 segno 1.6.6，在本机生成二维码。不要把管理员口令填入命令行、网址或问题报告。
- 独立 Ubuntu 24.04 实例名为 `JavArchive`，源文件在 `/opt/javarchive`。Docker 只在实例内提供 Unix 套接字。Compose 项目名为 `javarchive-phone-preview`，数据库卷为 `javarchive-phone-preview_postgres_data`。Windows Docker Desktop 的引擎、凭据和卷不参与部署。
- 电脑本地地址为 `127.0.0.1:18088`。API 限制 Host、Origin 和 Secure Cookie。只用面板显示的私网 HTTPS 地址登录。Tailscale 在该实例内运行 userspace 模式，不接管 Windows DNS、系统代理或其他设备的路由。只申请 TCP 8443 的 [Serve](https://tailscale.com/docs/features/tailscale-serve) 私网转发。访问范围仍由私网的访问策略决定。
- 管理口令、数据库密钥和首次绑定记录在 Linux 的 `/var/lib/private-preview`，节点状态在 `/var/lib/tailscale`。权限分别限制在目录 0700、机密文件 0600。具有本机用户、WSL root 或 Docker 控制权限的人有能力访问这些文件或容器环境。避免把电脑账号提供给其他人。
- 主机名、节点 ID 或用户 ID 改变时，监控程序停止自己的转发，其他已有 Serve 规则不会被清空。控制面板显示「手机入口已开启」表示专用节点通过 Tailscale 自身地址完成了证书链、主机名和 HTTPS 健康检查。此检查未覆盖手机侧 DNS、访问策略及 Safari，仍需在两台设备验证。
- 开启 HTTPS 前，请了解[证书透明度](https://tailscale.com/docs/how-to/set-up-https-certificates)会公开申请证书的设备域名，选择不含个人信息的名称。节点断线时后台定时重查。电脑休眠、停机或执行 WSL 全局关机都会中断访问。没有设置 Windows 登录时自动运行。

## 本机检查

在 PowerShell 执行以下命令。最后两条是可选的停止和恢复操作，可能打断已连接的手机。

```powershell
wsl.exe -d JavArchive -- /usr/local/sbin/ja-control status
wsl.exe -d JavArchive -- docker ps -a --format "{{.Names}} {{.Status}} {{.Ports}}"
wsl.exe -d JavArchive -- curl -fsS http://127.0.0.1:18088/api/v1/health
wsl.exe -d JavArchive -- tailscale serve status --json
wsl.exe -d JavArchive -- /usr/local/sbin/ja-control stop
wsl.exe -d JavArchive -- /usr/local/sbin/ja-control start
```

`https` 表示等待私网 HTTPS 授权。若点击授权按钮后仍停留在此状态，在 [DNS 页面](https://login.tailscale.com/admin/dns)核对 HTTPS Certificates。账户受组织管理时需管理员操作。

`tls` 表示已授权，尚未通过实际 TLS 连接检查。此期间保留前台 Serve，按 15 秒至 5 分钟间隔退避重试，通过后每两分钟复查。不要关闭证书验证。查看前台配置时使用上方 JSON 命令里的 Foreground 字段，实测此版本的纯文本命令可能显示空结果。`route` 表示转发配置与预期不符。先核查已有路由，避免重置他人配置。

## 恢复及更新

- 先在 Web 中导出资料，并在独立位置验证恢复。使用现有数据库备份工具时要指向此实例和项目。将数据库、管理口令和数据库密钥分别妥善保管。勿执行删除数据卷、注销发行版或恢复出厂设置。
- 同一台电脑恢复桌面入口时，将仓库 `scripts/windows-preview/JavArchive.pyw` 复制到上述本地目录，用 `python -m pip install --target "$env:LOCALAPPDATA\JavArchive\Lib" segno==1.6.6` 准备依赖。快捷方式运行 `pythonw.exe -I` 加上该脚本的完整路径。面板不需要管理员权限。
- `scripts/windows-preview/ja-start` 和 `ja-control` 是 Linux 辅助文件，安装在该实例的 `/usr/local/sbin`。示例 `daemon.json` 仅适用于此独立实例，地址池需避免和已有网络冲突。不要覆盖用户的通用 Docker 配置。
- 节点启动使用本地预先构建的镜像，禁用启动时拉取及构建。更新需先备份，停止服务，核对挂载与镜像来源，更新部署目录中的已审查代码，用同一 Compose 项目和 `compose.yaml`、`compose.phone-preview.yaml` 重建服务镜像，再启动并检查迁移退出状态和账号访问。保持数据卷、节点状态、口令文件和应用版本之间的对应关系。丢失凭据时先取回原件。
