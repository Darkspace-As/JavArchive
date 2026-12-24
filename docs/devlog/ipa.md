# 2026-12-24 · iPhone 和 iPad 包交付尝试

基于 78005ac，沿用 SwiftUI 工程、PrivateJournalCore 和应用 ID。增加 GitHub 手动签名、Windows 本地匹配检查、待签名设备包和可选的 Codemagic 手动工作流。已签名和待签名文件分开命名和保存。未修改正式发行门槛。

- 最新基线 [Apple job](https://github.com/Darkspace-As/JavArchive/actions/runs/51591539011/job/159457856097) 为 0 步，计费注释指向付款失败或限额。无已注册的自托管运行器，无历史 Actions 附件。Windows 机器无 Xcode。未重复空跑作业。
- Windows 用临时自签测试证书、两个合成设备标识和 CMS 载荷走本机检查。发现 PowerShell 密码重载选择错误，已修复。通过合成匹配测试、缺少文件拒绝测试。未用真实 Apple 证书签名。
- 运维测试 57 项通过，覆盖开发及 Ad Hoc 选择、签名身份不匹配、过期、设备列表为空、Bundle ID 变化和 arm64 模拟器拒绝。actionlint、Ruff、Bash 语法、Codemagic YAML 解析和发行静态检查通过。Swift 6.1.2 Linux Release 核心测试 13 项通过，3 项需要额外配置的用例跳过，SwiftUI 只做语法解析。真机脚本在 Linux 明确拒绝生成 IPA。
- 尚需可用的云端 Mac、已授权使用的 Apple 签名材料和实际设备验证。未提交或上传任何私钥、描述文件或密码。无已签名 IPA 或真机截图。

[安装及签名说明](../development/signed-ipa.md)

## 首轮云端反馈

推送 d048888 后，Linux 运行器恢复分配，两个 ARM Mac 作业仍在等待。Windows 无需购买 Mac 即可在云端编译。后续功能分支推送及手动签名使用 macOS 26 Intel 主机，真机仍指定 iPhoneOS arm64。PR 保留 Apple Silicon 模拟器检查。手动签名任务独立保留。

后端 72 项、前端、浏览器和私网 HTTPS 作业分别通过对应检查。云端运维测试在默认 umask 下暴露了私有文件初始权限问题，已改为创建时指定 0600，并验证已有不安全权限仍会被拒绝。修正后在 umask 0022 下运维 57 项、0077 下节点 6 项通过。审计报告仍有 Pillow GHSA-rr9w-vmjp-9cg9，保留发行阻塞。

## 公开仓库后的真机编译

[83b7d86 的 Apple 作业](https://github.com/Darkspace-As/JavArchive/actions/runs/51595979938/job/159472672356) 分配到 macOS 26 Intel，Xcode 26.6 (17F113)，iPhoneOS 26.5。首次 Release 编译退出 65。为消除 DeveloperToolsSupport 同名声明的歧义，显式指定 PrivateJournalCore.LibraryItem。日记与作品编辑器在 catch 中写入 self.error，避免给隐式错误常量赋值。

固定 XcodeGen 2.49.1 并校验下载摘要，保留失败编译日志。公开作业仅提供无签名包。手动签名作业单独运行，仅上传到有写权限的成员可见的发布草稿，避免公开设备标识。签名、安装与升级需要分别验收。

首轮 Mac 核心测试 13 项通过、3 项按配置跳过，模拟器编译也报告类型歧义。修复后本地通过 Swift 语法检查、Bash 语法检查、actionlint、发行静态检查与 57 项运维回归。Apple 复验与附件按提交记录在 [PR #2](https://github.com/Darkspace-As/JavArchive/pull/2)。

## 封面索引与真机目标

[22501bc 的编译记录](https://github.com/Darkspace-As/JavArchive/actions/runs/51599744001/job/159485308144) 只剩 JournalApp.swift 第 62 行跨模块写入 deferredCover 的错误。将列表项生成移入核心库，保留访问控制和拒绝把缺封面的索引行直接写回数据库的校验。新增关闭后再读取、收藏后封面保留、移除封面与重复生成列表项的回归测试。Linux Release 共 17 项，14 项通过，3 项需额外配置而跳过。另以普通客户端导入模块，单独检查应用保存、按需加载两个方法的类型。
