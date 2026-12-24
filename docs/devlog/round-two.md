# 第二轮开发记录

## 设备测试入口

2026-12-24 从远端 687445b 继续，工作区无待合并变更。Windows 无 xcrun、Xcode 和配对设备，仓库自托管运行器列表为空。[上次 Apple 任务](https://github.com/Darkspace-As/JavArchive/actions/runs/51578970538/job/159415954260) 注释显示付款失败或支出限制，执行步骤为零。没有重新提交空任务。新增本地开发归档、签名检查、导出、日志与 UI 测试附件。Bash 语法、Swift 语法及配置解析通过，未运行任何 Apple SDK 命令。

## 容器和在线共享

独立 Docker Engine 28.5.2、Compose 2.40.3 运行 PostgreSQL 16.16、迁移、API、Web、独立 Worker、Scheduler、无网络插件执行器和私有 HTTPS 网关。实网 TVmaze 新建、补全、跳过，个人字段保留。重复升级、完整栈重启和 pg_dump 隔离恢复后核对通过。两 Swift 会话共享评分笔记、旧 revision 409、Web 协议第三会话冲突、账号拒绝、退出、过期、证书不可信与断网通过。首次第三会话在 Linux 未自动附加安全 Cookie，修正测试为显式复用当前登录返回的安全 Cookie，并复测通过。[过程和输出](../development/docker-assurance.md)。没有手机可达私网地址与证书。

Python 3.12 测试 72 项、运维 43 项、ruff 和 release_check 通过。pip-audit 重新检查隔离环境 33 个固定依赖，Pillow 13.0.0 仍报 CVE-2026-137940，无修复版。[公告](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) 涉及 ImageMath 整数运算。backend/app/api/enrichment.py 指定 PNG/JPEG 并转 RGB，不调用 ImageMath。普通合成 TIFF 拒绝 422 且未入库已纳入测试。当前路径未发现触发条件，审计仍阻断发行。待上游发布修复后同时更新 pyproject.toml 和 constraints-ci.txt、重建镜像、复扫和回归。

## 原生 0.3 本机存储

引入 Swift Crypto 3.15.1，提交 SwiftPM 解析记录。SQLite v3 将封面与索引分离，避免保存时整库重读。新备份按记录加密、后台导入预览和确认，兼容原 JSON。200 × 200000 字节样本从导出失败到成功恢复，进程峰值 205024 → 41832 KiB。[四组数据及限制](../development/local-capacity.md)。Release 默认 12 通过、3 个条件测试跳过，条件测试分别在显式环境跑过。SwiftUI 只做语法解析。

## 连接诊断与来源边界

新增不带 Cookie 或登录信息的 HTTPS 健康检查，登录后显示服务心跳。详情刷新识别尚未提交的草稿、丢失响应后已保存的内容和他端修订，网络失败时仅保留当前会话同一查询页。未引入跨启动缓存。16 个 Swift Release 用例中 14 个含容量直接通过，另两个分别在真实网关与不受信任证书、断网环境中通过。仍需 Apple 运行。

复核 JavDB 网站条款、隐私说明和同账号仓库，分开列明资料交付及第三方登录的缺项，未索取或存储站点凭据。当前 Windows 网络配置为公共网络，未开放端口或改变信任库。在私有草稿保存已运行的 Web dist 和两份日志，未生成正式 tag。见[验收表](../development/current-acceptance.md)。

## 手机预览入口

用户暂时没有 Apple 签名环境、手机私网或确定的 JavDB 授权。新增 compose.phone-preview.yaml 与 scripts/phone_preview.py。使用第二个独立测试项目实跑回环后端验证，Windows Docker CLI 29.5.3 和 Linux Compose 2.40.3 两边的 config 通过。新增端口约束、凭据保留和私网设备名测试，运维 46 项通过。未安装 Tailscale，check 在 Windows 引擎不可用时停止。未开放公网或局域网端口，未在手机登录。

Docker Desktop 报错指向旧 dockerInference 套接字。暂存运行目录后第二处 engine.sock 同样不可访问，系统拒绝改名。原运行目录已恢复，未改权限、镜像或用户配置。两套 WSL 隔离 Docker 测试栈均停止，数据卷保留。
