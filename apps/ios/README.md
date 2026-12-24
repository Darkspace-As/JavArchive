# JavArchive · iPhone 与 iPad

目标 iOS / iPadOS 17+。沿用 PrivateJournalCore、应用目录和 com.darkspace.javarchive.privatejournal。旧 Connect 的 Bundle ID、快照和数据库尚未取得，不能用本工程覆盖旧安装。

## 安装和构建

[设备归档、安装、升级与截图证据](../../docs/development/device-beta.md)

在 Mac 上选好 Xcode 26、iOS SDK 及一个可用模拟器。进入此分支的 apps/ios 目录。

```sh
brew install xcodegen
bash verify-apple.sh
bash test-simulators.sh
open JavArchiveJournal.xcodeproj
```

第一个脚本执行核心单元测试、生成工程、无签名构建模拟器目标。第二个脚本临时创建 iPhone 和 iPad 模拟器，运行新增、编辑、重启和搜索测试，只删除本次创建的测试设备。在 Xcode 选 JavArchiveJournal、选择 iPhone 或 iPad 模拟器并运行。真机需选择自己的开发团队、可用 Bundle ID 与签名配置，设备需信任开发者并开启开发者模式。改变 ID 会建立新的数据容器，先导出备份。未生成 IPA、未发布 TestFlight。Apple 作业仍需实际运行。

Linux 可以在安装 libsqlite3-dev 和 Swift 5.9+ 后执行 swift test --jobs 2 和 swiftc -parse App/*.swift。只覆盖核心及语法。默认跳过需要真实 HTTPS 的测试。

## 两种使用方式

- **本机**。从首页加号录入编号、标题，可从系统照片选择器选择有权使用的非露骨封面，生成 JPEG 缩略图。填写演员、片商、日期、清单、笔记。详情可以收藏、记录今天，编辑页可指定日期或移除单次观看。搜索覆盖本机资料、清单、JavDB 链接和笔记。编号检索允许省略空格和连字符，兼容全角。足迹按最近观看排序，评分榜来自个人评分。原有日记独立保留。
- **服务器**。按[私有 HTTPS](../../docs/deployment/private-access.md)设置可信 DNS、证书、网络、Secure Cookie 和 Host。先在 Web [启用 TVmaze](../../docs/plugins/sources-live.md)。设置 → 服务器与 JavDB，输入根地址（如 https://archive.example.test:8443）和 JavArchive 管理员账号。在线 → 输入剧名 → 查询并预览 → 选一项保存 → 同步页刷新 → 资料库下拉刷新后搜索。详情可改个人记录、查看关联作品、记录观看、加入清单和重新查询来源。服务端来源不会覆盖个人字段。
- **JavDB**。可从账号页去官网，也可在本机作品编辑页粘贴 https://javdb.com/v/ 加字母数字 ID 的链接，详情点按核对。链接随作品备份。仅限手动书签，不会自动查询、同步或验证页面是否存在。没有接管网站登录或读取浏览器 Cookie，站内登录不授予本应用 API 权限。不要把站点密码填到服务器配置。

服务器模式以 PostgreSQL 为准，客户端不持久化账号内容。只保存成功连接的主机地址，密码不落盘，内存会话禁止跟随跳转。退出会撤销会话并移除服务器视图；网络失败会提示在 Web 撤销。应用进程重启后重新登录才能看到服务器记录。登录不会上传本机库。离线可退出回本机，未提交的服务器草稿不会自动排队。个人记录用 revision 防止覆盖，冲突时保留当前草稿、显示服务器摘要，明确确认后才能丢弃草稿；观看重试复用同一 UUID。未实现跨端离线双向同步。

## 备份与恢复

本机使用 Application Support/PrivateJournal/journal.sqlite。首次打开在事务内从 v1 升至 v2，增加 library 表，不改写原日记。未知版本、缺表或损坏时停止，不自动清空。升级前在设备测试环境保存整个旧应用数据容器，回退只在副本上验证，避免用旧版打开 v2。

设置 → 存储与备份 → 导出完整备份。**文件是明文 JSON**，含本机缩略图、作品、私人记录和全部日记，限 32 MB。使用受保护的位置，勿提交仓库。请定期在另一个模拟器或独立安装从「选择备份并预览」核对数量后确认，重启后抽查作品和日记。仅导入可信文件；同一 ID 内容相同跳过，不同内容或编号冲突会整批回滚，不自动覆盖。无法打开损坏库时保留原文件，在新容器恢复已有导出。此操作不包含服务器，后者用[独立备份和恢复](../../docs/deployment/backup.md)。

本机目录尝试使用 completeUntilFirstUserAuthentication 并排除系统备份。卸载前务必独立导出。设置可隐藏封面，进入后台使用隐私遮罩，无法保证阻止截屏。无应用级加密或生物识别锁。本机资料库目前整库读取，超大库性能和导出上限仍需改进。

## 验证清单

1. 使用 iPhone、iPad 各一台模拟器，检查横竖屏、侧栏、大字体、深浅色、VoiceOver、后台遮罩、选择和移除封面。iOS 26 使用系统玻璃效果，旧系统回退到系统背景。
2. 检查旧版升级、备份冲突取消、干净容器恢复，断网、过期登录、切换主机、重复提交、Web 同时修改、退出后禁止返回上一账号。
3. 真实 HTTPS 测试只在隔离环境启用。先按来源文档的 live_tvmaze.py 在临时库导入一部作品，再启动启用了 APP_SECURE_COOKIE 的 API，地址固定为 https://127.0.0.1:56456，使用测试运行环境已信任且 SAN 包含该 IP 的证书。为测试进程设置临时 ADMIN_PASSWORD 和 JAVARCHIVE_IOS_TEST=1，然后 swift test。若同时启用 JAVARCHIVE_LIVE_TVMAZE=1，需另启动 python -m app.tasks.worker，等待来源间隔后执行。测试会修改该临时库。不要在生产库或个人库运行。
