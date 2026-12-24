# iPhone 与 iPad 开发测试版

[Windows 与签名 IPA](signed-ipa.md) · [本轮验收](current-acceptance.md) · [PR #2](https://github.com/Darkspace-As/JavArchive/pull/2) · [Apple 作业](https://github.com/Darkspace-As/JavArchive/actions/workflows/ci.yml?query=branch%3Afeat%2Fcodex-usable-app)

当前无实测 IPA。模拟器产物不能装到手机。以下步骤在有 Apple SDK 的 Mac 上执行。使用同一签名团队、原 Bundle ID `com.darkspace.javarchive.privatejournal` 和原应用目录，保留数据连续性。若旧 Connect 的标识或团队不明，先保留旧安装和导出，单独核对，切勿覆盖。

## 模拟器及证据

选择 Xcode 26、安装 iOS 模拟器运行时和 XcodeGen。获取分支后在仓库根运行。

```sh
cd apps/ios
bash apple-evidence.sh
```

执行核心测试、无签名模拟器编译、临时 iPhone 和 iPad UI 测试。记录 Git SHA、工作区状态、SDK、Xcode 和日志在 apple-results。Xcode 打开各自的 xcresult，在测试附件查看合成资料的真实界面。CI 保留 apple-simulators 产物 14 天，须有仓库读取权限。失败时也收集已有日志。模拟器截图不代表设备截图。

## 设备安装与导出

1. 按 [Apple 开发设备分发说明](https://developer.apple.com/documentation/xcode/distributing-apps-to-your-development-devices) 登录 Xcode 开发者账号，配对测试设备、开启 Developer Mode，在同一团队登记 iPhone 与 iPad。开发证书及私钥留在 Mac 钥匙串。描述文件需覆盖两台设备。
2. 直接运行可以用 xcodegen generate 后打开 JavArchiveJournal.xcodeproj，选应用 target 和原 Team，自动签名。选择已配对设备，Product → Run。个人团队的权限和配置文件有效期以 Xcode 实际结果为准。
3. 需导出开发 IPA 时，在 apps/ios 下使用下面命令。默认使用已配置的签名资料。只有在团队允许 Xcode 更新配置文件时，额外设置 ALLOW_PROVISIONING_UPDATES=1。脚本不会自动上传或安装。

```sh
export DEVELOPMENT_TEAM=实际的十位团队ID
bash archive-device.sh
```

4. 检查 device-build 下 SHA 对应的 build.log、archive.xcresult、签名校验、export 中的 IPA 和 sha256.txt。通过 Xcode 设备管理窗口将 IPA 安装到注册设备，或在同一台 Mac 上使用下方命令，分别替换设备标识和实际归档路径。IPA 不能通过普通网页链接直接安装。签名文件、设备 ID 和原始真机日志勿提交。
```sh
xcrun devicectl list devices
xcrun devicectl device install app --device "$DEVICE_ID" "$ARCHIVE/Products/Applications/JavArchiveJournal.app"
```

## 升级抽查

在空白测试设备安装上个可签名版本，写入合成作品、缩略图、清单、评分、观看、日记，独立导出并保存。保留安装，用同团队同 ID 新构建覆盖，检查启动、笔记、搜索和导出。用另一空白安装演练取消、错误文件、预览、确认、重复导入和冲突回滚。核对两个设备上相同服务器账户的刷新、过期与并发修改。记录系统、SDK、提交、时间及去标识截图，单独保管。不要卸载个人设备的原有应用。
