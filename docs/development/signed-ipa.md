# 在 Windows 准备 iPhone 和 iPad 的签名 IPA

当前分支 `feat/codex-usable-app`，应用标识 `com.darkspace.javarchive.privatejournal`，最低系统版本 17。暂未生成可下载的签名 IPA。

## 1. 签名资料留在本机

在本机专用目录 `%LOCALAPPDATA%\JavArchive\Signing` 放入一份含私钥的 .p12 和一份 .mobileprovision。只有 .cer 无法完成签名。需要原有签名团队、匹配应用 ID、有效期内的证书和描述文件。确认 iPhone 和 iPad 的设备 ID 都列在其中。可以选 Apple Development 加开发描述文件，或 Apple Distribution 加 Ad Hoc 描述文件。App Store 描述文件不能用来直接安装到两台设备。

在项目根目录用 PowerShell 执行以下命令，口令只在本机输入。可通过 -Directory 指定其他专用目录。

```powershell
& .\apps\ios\check-signing.ps1
```

检查使用临时密钥存储，验证 CMS 签名完整性、证书与私钥、有效期、证书和描述文件的匹配关系、团队和应用 ID，输出分发方式与设备数量。此处不校验 Apple 根信任链，实际归档时还要通过 Apple 工具验证。两台已登记也不能证明就是目标两台，需在开发者后台核对。不要把密码、证书、设备 ID 或描述文件发进聊天或提交到仓库。

## 2. 选择受信任的云端 Mac

### GitHub Actions 手动签名

1. 确认仓库允许 GitHub 托管的 macOS 作业。当前仓库是公开仓库，签名包只能交付给有写权限的人。
2. 仅在确认允许在 GitHub 处理签名资料后，在[仓库 Actions Secrets](https://github.com/Darkspace-As/JavArchive/settings/secrets/actions) 配置下表。不要用普通变量。建议用本地 `gh secret set` 的标准输入传递内容，避免写到命令历史。限制可写仓库的人员，签名后移除临时 Secrets。禁止在不受信任的分支运行签名。
3. 核对 PR #2 的最新提交，确认工作流与签名脚本可信。在仓库根目录手动运行下方命令。此操作会启动 CI 和 macOS 作业，可能消耗额度。普通 push 和 PR 不会执行签名步骤。
4. 在[GitHub Releases](https://github.com/Darkspace-As/JavArchive/releases) 找到同一提交对应的「已签名真机测试包」草稿。使用有仓库写权限的账号登录后下载 .ipa 并核对 sha256.txt 和 environment.txt。保持草稿状态。已签名 IPA 内含设备描述文件，勿公开。未签名包名称包含 unsigned，不能直接安装。

| Secret 名称 | 内容 |
|---|---|
| IOS_P12_BASE64 | .p12 二进制文件的单行 Base64 |
| IOS_P12_PASSWORD | .p12 导出口令，空口令时可省略 |
| IOS_PROFILE_BASE64 | .mobileprovision 原文件的单行 Base64 |

```sh
gh workflow run ci.yml --ref feat/codex-usable-app -f signed_ipa=true
```

签名作业仅在指定仓库和分支的手动运行中读取上述 Secrets。使用临时钥匙串，按描述文件匹配身份，归档并导出，清理临时签名材料。导出后解包核查 Apple 签名、团队、描述文件、iPhoneOS arm64 平台、设备族和应用 ID。模拟器及正式发行检查仍独立执行。

### 其他可选环境

- 自有或受信任的 Mac 已有签名团队时可按[本地归档说明](device-beta.md)直接导出，保留原团队和应用容器。
- 可选的 Codemagic 配置位于仓库根目录。需先由仓库所有者决定是否授权该服务访问项目并处理签名资料。选择目标分支，配置匹配的 Ad Hoc 分发证书和描述文件，再手动启动 `ios-device-ad-hoc`。没有自动上传或发布配置。未经授权不要连接仓库。

## 3. 真机核验

安装到已登记设备后，分别核对启动、搜索、写入和独立备份恢复。在设置中填写个人私网的 HTTPS 根地址，检查连接、登录和刷新。覆盖升级前先保存独立备份，尤其不能直接覆盖签名团队或来源不明的旧 Connect 安装。记录两个设备系统版本、提交和实际结果。对签名工具和 Windows 安装环境另行验收。

公开仓库的签名作业使用独立权限，签名材料只在手动签名步骤读取。签名产物不上传到 Actions 的普通附件区。无权写入仓库的账号无法获取签名草稿。关于设备标识和草稿权限，参阅 [Apple TN3125](https://developer.apple.com/documentation/technotes/tn3125-inside-code-signing-provisioning-profiles) 和 [GitHub Releases 文档](https://docs.github.com/en/rest/releases/releases)。

参考 [Apple 设备分发](https://developer.apple.com/documentation/xcode/distributing-apps-to-your-development-devices)、[Apple Ad Hoc 描述文件](https://developer.apple.com/help/account/provisioning-profiles/create-an-ad-hoc-provisioning-profile/)、[GitHub macOS 签名](https://docs.github.com/en/actions/how-tos/deploy/deploy-to-third-party-platforms/sign-xcode-applications) 和 [Codemagic 签名配置](https://docs.codemagic.io/yaml-code-signing/signing-ios/)。
