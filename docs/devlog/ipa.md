# 2026-12-24 · iPhone 和 iPad 包交付尝试

基于 78005ac，沿用 SwiftUI 工程、PrivateJournalCore 和应用 ID。增加 GitHub 手动签名、Windows 本地匹配检查、待签名设备包和可选的 Codemagic 手动工作流。已签名和待签名文件分开命名和保存。未修改正式发行门槛。

- 最新基线 [Apple job](https://github.com/Darkspace-As/JavArchive/actions/runs/51591539011/job/159457856097) 为 0 步，计费注释指向付款失败或限额。无已注册的自托管运行器，无历史 Actions 附件。Windows 机器无 Xcode。未重复空跑作业。
- Windows 用临时自签测试证书、两个合成设备标识和 CMS 载荷走本机检查。发现 PowerShell 密码重载选择错误，已修复。通过合成匹配测试、缺少文件拒绝测试。未用真实 Apple 证书签名。
- 运维测试 57 项通过，覆盖开发及 Ad Hoc 选择、签名身份不匹配、过期、设备列表为空、Bundle ID 变化和 arm64 模拟器拒绝。actionlint、Ruff、Bash 语法、Codemagic YAML 解析和发行静态检查通过。Swift 6.1.2 Linux Release 核心测试 13 项通过，3 项需要额外配置的用例跳过，SwiftUI 只做语法解析。真机脚本在 Linux 明确拒绝生成 IPA。
- 尚需可用的云端 Mac、已授权使用的 Apple 签名材料和实际设备验证。未提交或上传任何私钥、描述文件或密码。无已签名 IPA 或真机截图。

[安装及签名说明](../development/signed-ipa.md)
