# 来源清单与真实验收

[JavDB 资料和账号授权条件](javdb-acceptance.md)

| 入口 | 实现和数据 | 授权与实测 |
|---|---|---|
| JSON、CSV | backend/app/catalog/exchange.py、api/catalog.py，作品编号、标题、日期、时长、说明、关联 UUID 和来源 | 管理员导入已有资料，非在线查询 |
| 官方插件 | plugins/official/metadata-tools/src/javarchive_official/__init__.py，合成、JSON、规范化、导出 | 离线，不提供外部资料 |
| 授权增量 JSON | backend/app/sources/http_feed.py，编号标题、日期时长、说明来源，每页 100 | 默认无登记，需自有或获授权 HTTPS 地址及游标契约，目前不支持密钥，模拟测试通过 |
| TVmaze | backend/app/sources/tvmaze.py，片名搜索、数字 ID 查询，标题、首播、单集时长、纯文本简介、来源链接 | [官方 API](https://www.tvmaze.com/api) 无密钥，CC BY-SA，真实读取与更新通过 |
| JavDB | 主分支、整合分支及其可见历史未找到可用适配器。本分支 apps/ios/App/LibraryHome.swift、PrivateJournalCore/Library.swift 支持本机手动填写官网作品书签，仅在用户点按时打开外部网页。另有同账号 javdb-client-scripting 的 README 标明账号登录未实现 | [官网](https://javdb.com/about) 首页 HEAD 200。未确认获准的第三方登录回调、API 地址、允许字段与频次。网页状态不作为应用凭证，不导入 Cookie。需服务方文档、客户端登记和可交互的测试账号，密钥不要发到聊天或仓库 |

## TVmaze 操作

1. 在 Web 管理员插件中心启用 TVmaze，参数为 {}。采集中心选择 TVmaze，保留来源记录，按需勾选其余字段。核对许可后确认授权并填写依据，启用保存。每个数据库仅建一个此类来源。对外分享适用数据时保留署名、变更说明并遵守相同方式共享要求。
2. 输入片名（纯数字片名用 ? 前缀），预览后选唯一编号，提交任务。片名发往 TVmaze，不写入任务。单次搜索返回服务提供的有限匹配集，接口无下一页。后台只读取所选 ID，必须运行 Worker。服务器资料列表和任务支持 limit、offset。
3. 任务页检查完成时间、更新、跳过和冲突数。再次提交相同 ID 检查更新。默认只补全，优先级模式允许更新同源未锁字段。不同来源不会按标题自动合并。人工冲突在审核页处理。预览与提交间隔至少 15 秒，任务遇到限流退避至少 300 秒，临时失败最多三次尝试。预览失败手动重试，429 等待、503 暂时不可用。单次 socket 5 秒，进程上限 15 秒。
4. 固定 api.tvmaze.com HTTPS，不跟随跳转，不传凭据或抓取网页。自定义来源仍走原有 DNS 白名单验证。TVmaze 内容署名在详情及预览，简介去除 HTML，未获取海报、视频。

## 复现实网检查

在 Linux 已安装开发依赖的 backend 目录，使用独立全新 PostgreSQL 库（名字以 _ci_test 结尾），设置 POSTGRES_* 和临时 ADMIN_PASSWORD，停止该测试库其他 Worker。运行 alembic upgrade head，再运行 JAVARCHIVE_LIVE_TVMAZE=1 python tests/live_tvmaze.py。该命令向外部发送公开片名并在测试库写资料，默认 pytest 不执行。模拟案例见 tests/test_http_feed.py。不要在个人库运行。
