# 可用性开发记录 · 2026-12-24

## 基线和升级

远端 integration/unified-archive = 0f183dea2c9457e4e68e183ca749e02dca8e766c，存在 apps/ios。本分支从这里新建。Connect 远端未找到，主库所有可见分支和本机 Documents、Downloads、Desktop 按项目名查找未发现快照。未删除旧项目。
[旧 CI](https://github.com/Darkspace-As/JavArchive/actions/runs/51567758711) 的 backend、dependency-audit 检查注释指向付款失败或支出上限，未启动，日志不存在。保留审计和原有门槛，提交 npm 锁并增加 Apple SDK 模拟器编译门槛。

- Windows 11 无 Apple SDK。Python 3.13 安装、pip check、ruff、release_check 通过。Windows 后端 54 过 16 失败，运维 35 过 8 失败，涉及 POSIX 子进程、Unix socket 与文件权限。WSL Ubuntu 24.04 的 Python 3.12 全量后端 70、运维 43 通过。Swift 6.1.2 Linux 原有 6 项通过。
- Node 24 安装及 npm ci、11 项测试、生产构建通过，npm 审计 0。Docker Desktop 未就绪，独立 PostgreSQL 16.10、Uvicorn、Vite 代理启动，首页及健康检查 200，未知账号 401，管理员登录和读库 200，注销 204，随后 /me 401。
- 在新库升至 0013 后写入合成作品、编号、收藏、8 分、笔记。升至 0014 并再次 upgrade head，核对作品、收藏、评分、笔记。pg_dump -Fc 后 pg_restore --exit-on-error 到独立新库，再查一致。Compose 的升级脚本也增加个人记录断言。生产数据未操作。未验收 Docker、签名或实机。

## 本机存储和审计

Swift 7 项通过。模拟 v1 库迁到 v2，导出 102 条日记和 1 部作品，隔离文件预览、确认、重开、查询、重复导入及后段冲突整批回滚通过。文件选择器尚需 iOS 交互实测。
WSL 包含开发依赖的 pip-audit 提示 pytest、Pillow。升级 pytest 9.0.3 后 70+43 通过，复扫仍有 Pillow 13.0.0 GHSA-rr9w-vmjp-9cg9，报告无修复版本，未忽略，阻止发行。

## TVmaze 资料接入

WSL Ubuntu 24.04，PG 16.16。FastAPI TestClient 通过真实管理员会话、插件子进程、外部 HTTPS、实际任务 claim 和 execute_claim，对 [TVmaze 768](https://www.tvmaze.com/shows/768) 预览 10 选 1，首轮新增，第二轮勾选说明并补全，第三轮跳过。原 UUID、个人记录、观看记录保留，退出后 401。pg_dump 恢复到另一独立库，核对 157 字符简介、收藏、评分 8、测试笔记、观看次数 1。未宣称上游恰好发生内容变动。另跑模拟和回归，后端 71、运维 43、Web 11 通过，ruff、TS/Vite 成功。JavDB 暂无服务授权。Apple 检查 159402438863 为计费阻塞，零步骤。

## SwiftUI 与服务器

0.2 原生候选。沿用本机 SQLite，新增照片选择器缩略图、封面网格、足迹、收藏、个人评分榜、清单和关联资料。服务器使用独立临时会话，支持作品与筛选、私有封面、个人记录 revision、观看 UUID、清单成员、TVmaze 预览、提交和任务。无自动全量上传或离线写入队列。系统 TabView、iPad 侧栏适配、iOS 26 玻璃效果有旧版回退。

WSL Swift 6.1.2 核心 10 项通过，包含临时证书信任隔离于测试进程的 HTTPS 集成。真实 Uvicorn + PostgreSQL 16.16、Worker，拒绝未授权账号、管理员登录、会话隔离、过期 revision 冲突、重复观看写入、个人筛选、实际 TVmaze 搜索并提交已有作品、轮询至跳过、退出通过。SwiftUI 文件 swiftc -parse 成功，未进行 Apple 类型检查与 UI 运行。Python 3.12 后端 72、运维 43 通过。原有 ./scripts/ci/browser_smoke.py 在 Windows 发现 Vite Host 重写引发 403、语言控件精确标签缺失及 worker 网络模拟不一致，已修复。

## 浏览器与 Apple 验收入口

Vite 开发及预览代理保留请求 Host，语言选择器提供可访问名称。测试用本机转发器统一断开页面与 Service Worker 对源站的访问，单独验证浏览器离线，保留缓存和注销断言。每轮使用独立测试编号，不删除旧数据。旧 Playwright 1.56 的 Firefox 在 Windows 出现并行配置错误，更新至 1.66.1，三款浏览器同一轮完整通过。覆盖登录、搜索、个人笔记、语言切换、五种屏宽、隐私锁、注销失败、退出与离线缓存。环境为 Windows + PostgreSQL + Uvicorn + Vite preview。Web 11 项、构建、release_check 和 docker compose config --quiet 通过，未跑容器端到端。

新增 XCUITest 与临时 iPhone、iPad 运行脚本，接入 Apple CI。SwiftUI 与测试文件语法、Bash 语法、两份 YAML 解析通过。无 Apple SDK，尚未执行 xcodebuild。

## JavDB 手动引用与检索

本机编辑器支持粘贴规范的 JavDB 作品页，详情由用户主动选择在浏览器核对。仅支持 https://javdb.com/v/ 加字母数字 ID，不允许账号、令牌参数、片段或其他域名。只存用户提供的书签，不向网站自动发请求。搜索编号可省略空格和连字符，兼容全角。身份去重规则保持不变，避免升级时合并历史编号。

Linux Swift 11 项全部通过，包括对旧记录、无效链接、独立恢复后链接一致性和检索的检查，并重新跑了 HTTPS 与真实来源测试。第二轮 Playwright 三引擎也通过。Apple [检查注释](https://github.com/Darkspace-As/JavArchive/actions/runs/51578741242/job/159415196428) 明确提示付款失败或支出上限，未执行构建。
