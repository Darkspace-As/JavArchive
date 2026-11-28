# 插件契约（草案，尚未实现）

v0.3.0 提供独立 SDK 包及 Python entry point 注册组 javarchive.plugins。插件类型 importer、exporter、normalizer、provider、notification 等。清单含 id、version、sdk_version、类型、配置 schema、权限声明。插件仅返回经过 schema 验证的结构化数据；核心负责入库。

生命周期：发现、兼容检查、配置、启用、执行、停用。默认关闭外部插件。插件执行须记录任务 ID、版本、错误并限制超时。可信进程内插件拥有宿主权限，不得称为沙箱；不可信插件后续以无数据库凭据的独立低权限容器运行，受资源、文件和网络策略限制。示例仅使用合成资料。API 兼容规则与契约测试在 v0.3.0 冻结。
