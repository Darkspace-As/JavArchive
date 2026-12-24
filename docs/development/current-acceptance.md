# JavArchive 第二轮验收

分支 [feat/codex-usable-app](https://github.com/Darkspace-As/JavArchive/tree/feat/codex-usable-app) · [PR #2 与精确提交](https://github.com/Darkspace-As/JavArchive/pull/2/commits) · 原生 0.3 开发候选。以本文件所在提交为准，PR 说明记录对应完整 SHA。尚无 IPA 或稳定版。

[Windows 与签名 IPA](signed-ipa.md) · [没有 Mac 时先试用 Web](../deployment/phone-preview.md) · [设备安装与签名](device-beta.md) · [私网连接](../deployment/private-access.md) · [私有 Web 构建附件](https://github.com/Darkspace-As/JavArchive/releases/tag/untagged-2c0d29cfced3e904d525)

| 检查 | 当前结果 | 实际范围 |
| --- | --- | --- |
| Apple SDK / 模拟器 | 复验中 | [云端 Mac 已启动](https://github.com/Darkspace-As/JavArchive/actions/runs/51595979938/job/159472672356)，Xcode 26.6、iPhoneOS 26.5。已修复名称冲突及封面属性写权限错误。见 [PR #2](https://github.com/Darkspace-As/JavArchive/pull/2) 对应提交结果 |
| 真机归档、安装、覆盖升级 | 待配置 | 保留应用 ID，[Windows 签名前检查与云端导出](../devlog/ipa.md)已实现。仍需签名证书私钥、描述文件及匹配设备。Connect 未取回 |
| Docker 全栈 | 通过 | [隔离环境](docker-assurance.md) 8 个服务角色，迁移退出 0，其余运行。仅回环发布私有 HTTPS |
| PostgreSQL | 通过 | 旧库升级、重复迁移、服务重启、独立恢复，比较整行数据。[输出](../devlog/evidence/docker-round2.txt) |
| Swift HTTPS | 核心通过 | 检查连接与心跳、两会话刷新、第三会话按 Web 协议提交冲突、拒绝账号、证书错误、断网和退出。过期另用 API 验证。[结果](../devlog/evidence/swift-gateway.txt) |
| 手机 Web 预览 | 节点通过 | [专用节点](../deployment/windows-preview.md) 已获授权。经 Tailscale Serve 实测 TLS 1.3、页面、数据库健康、两个登录会话、资料查询、退出及失效。见[实测记录](../devlog/windows-preview.md) |
| 真实 iPhone / iPad 共享 | 待验证 | 电脑自测已通过。尚需两台设备在同一私网验证 Safari 登录、编辑与刷新。原生仍需签名安装 |
| 加密备份、迁移 | 核心通过 | [四组容量与恢复](local-capacity.md)，Linux Swift Release。iOS 文件选择、取消、导出失败及独立安装恢复未验 |
| TVmaze | 通过 | 实际 HTTPS 预览 10 条，选 768。独立 Worker 新增、补全、跳过各 1，保留个人数据 |
| JavDB | 未接通 | [作品资料和账号认证分开验收](../plugins/javdb-acceptance.md)。官网和书签仅作人工引用 |
| 离线能力 | 局部 | 同一会话当前页网络失败可继续看上次结果。无跨启动服务端缓存、离线提交队列或双向同步。[隔离设计](../adr/0004-online-and-device.md) |
| 自动回归 | 分环境通过 | Python 后端 72、运维 57。Swift 16 个用例中 14 项一起通过，2 个环境用例单跑通过。SwiftUI 语法通过，未做 Apple 类型检查 |
| 前端构建 | 通过 | 从实际 Web 容器提取 9 个静态文件，逐个比对 HTTPS 响应。未重跑上一轮三浏览器 UI |
| 安全和发行 | 阻塞 | Pillow 13.0.0 仍有 [CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)，尚无公告修复版本。保留审计、性能及正式发行门槛 |

## 构建附件

在手机登录有仓库写权限的 GitHub 账号，打开上方私有草稿，下载 JavArchive-web-round2.zip。仅含 Web dist，需要服务器 Nginx 和 API。它不包含 iOS 应用或服务器镜像。SHA-256 为 `1569f16cdbcbbdd601d9ae7e9a9e45593033fb1884d887ef7d2232f34b607906`，对应 frontend Git 树 `61a6562fb732fcd3d09b133d94d33dbc38191984`。没有发布 tag、正式 Release 或私有镜像。

## 下一次 Apple 验收

GitHub 账户拥有者检查 [Billing & plans](https://github.com/settings/billing) 的待付款、付款方式、Actions 额度与预算。确认允许使用 macOS runner 后再对目标提交运行 CI 一次。也可在签名 Mac 上按设备文档执行。模拟器通过仍需真机升级、连接与恢复验证。

[本轮开发日志](../devlog/round-two.md) · [上一轮历史](../devlog/usable-app.md) · [正式发布门槛](release-acceptance.md)
