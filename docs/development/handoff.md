# JavArchive — RC.9 历史交付报告

开发已继续，当前记录见 [可用性开发日志](../devlog/usable-app.md)。

交付状态：v1.0.0-rc.9，候选版收尾修订。源码位于私有仓库 main，保留原有开发日志、13项数据库迁移及34张业务/运维表。未发布正式稳定版本、镜像、公开入口或实际部署。

## 已交付

结构化资料库、字典、别名、私有封面、搜索及日历、个人收藏/评分/笔记、可信插件 SDK 和无网络执行器、授权 JSON 来源适配器、后台任务和定时计划、增量合并与冲突保护、质量检查、加密备份和独立恢复、私网 HTTPS 配置、中英日部分国际化与响应式 PWA。实际外部接口未登记，内置 Synthetic 为合成数据。独立插件容器并非任意恶意代码沙箱。

## 最终核实的证据

- RC.8 run 46225421957：5项作业全部成功，含13迁移、加密恢复、隔离 HTTPS。
- RC.9 run 46227059606：后端、前端、集成、私有HTTPS成功；浏览器安装失败（Ubuntu26.04不支持当前 Playwright）；依赖审计作业运行成功但扫描退出码均1；候选打包跳过。
- 实际依赖审计产物 15296124313：Python Pillow/Starlette 共62条漏洞记录，npm Vite 1个高危包。收尾修订升级 Pillow 13.0.0、FastAPI 0.142.1、Starlette 1.6.0、Vite 6.4.6；固定浏览器作业 Ubuntu24.04，审计必须成功才允许打包。新提交尚未验收，不宣称安全或兼容性已经通过。
- RC.9 100k PostgreSQL count+page p95（ms）：精确6.47、子串200.52、全文870.74、模糊1492.64、日期38.34、组合188.03。精确、子串及组合达标，全文与模糊未达目标。无真实并发性能结论。

## 使用和维护入口

[安装部署](../deployment/local.md)、[使用指南](../guide/user-guide.md)、[私有HTTPS](../deployment/private-access.md)、[备份恢复](../deployment/backup.md)、[插件管理](../plugins/operations.md)、[镜像](../deployment/images.md)、[升级](../deployment/upgrade.md)、[验收](release-acceptance.md)、[人工验收](manual-acceptance.md)。

候选代码仅用于授权私有测试环境。正式使用前需确认收尾 CI、依赖审计、前端锁文件、浏览器及实际设备、真实来源授权、性能目标、生产迁移与回滚、镜像安全。不得将测试通过等同于生产安全。用户决定结束本轮开发，未完成事项单独保留；不自动创建稳定 tag 或 Release。
