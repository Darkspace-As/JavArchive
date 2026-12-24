# JavArchive — 私人日记原生候选

此目录是新建的独立、通用私人日记模块，不是丢失的 Connect 源码恢复，也不包含外部目录检索、内容推荐、网络请求、媒体播放或下载。当前仅允许手动录入自己的标题、日期、评分和笔记。没有预载真实资料。

## 本地开发

- Swift Package 核心：Swift 5.9+，SQLite 系统库。Linux 需要 libsqlite3-dev；在本目录执行 `swift test --jobs 2`。
- iOS/iPadOS 17+ 源码：在 macOS 安装兼容的 Xcode 和 XcodeGen 后，于本目录执行 `xcodegen generate`，打开生成的 JavArchiveJournal.xcodeproj，选择模拟器构建。真机需开发者自行配置签名。XcodeGen 配置尚未在 macOS 实际生成验证。
- 使用系统 TabView、NavigationStack、Form 和 sheet，不模拟系统 Liquid Glass；新 SDK 下的实际渲染待验证。尚无专用图标、完整主题、iPad 分栏、多语言界面或 IPA。
- 临时独立 bundle ID com.darkspace.javarchive.privatejournal 避免覆盖未知旧安装。不是已确认的 Connect 原 bundle ID。

## 存储与隐私

SQLite schema 2（保留 v1 日记，事务添加 library 表），参数化 SQL，事务初始化，UUID 写入幂等、分页、日期和长度校验；错误不包含个人文本或数据库路径。打开失败、未知版本或损坏时不重置数据库。应用层在主线程串行调用核心。

iOS 应用尝试为目录及数据库启用 completeUntilFirstUserAuthentication 文件保护，并排除系统备份（均待真机验证）；不是应用级加密，设备首次解锁后文件不等于持续锁定。切换后台时根视图和编辑页显示隐私遮罩，不能保证拦截系统所有截图、录屏或任务切换器快照；不是 Face ID 锁。数据库不与 Web/PostgreSQL 自动同步。

在设置 → 存储与备份导出明文 JSON（32 MB 上限），安全保管后可在另一安装预览和恢复。只导入可信文件，冲突整批回滚。请只录入合成测试资料，不要将候选作为唯一私人资料副本。

## 验收

2026-12-24：Swift 6.2.1/Linux、SQLite 3.46.1 上核心 6 项 XCTest 通过，SwiftUI 两文件通过 swiftc 语法解析，project.yml 通过 YAML 解析。未执行 Apple SDK 类型检查、XcodeGen 生成、iOS 模拟器、真机、签名、IPA、系统数据保护验收。主项目 CI 仍失败，根因未确认。
