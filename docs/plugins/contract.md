# 插件契约 v1
SDK 版本 1，包 javarchive-plugin-sdk，Python entry point 组 javarchive.plugins。插件类无参构造，提供 Manifest、config_model、input_model 和 run(config,payload) -> PluginResult。Manifest 包含 id、name、version、sdk_version、kind、description、permissions，当前 kind 支持 importer、provider、normalizer，输出 WorkDraft 列表（最多 500 条），只支持基础资料字段。Exporter、通知、事件钩子和更多关联字段待后续 SDK 扩展。

发现：只扫描已安装且审核通过的发行包；内置默认批准，其他通过 TRUSTED_PLUGIN_DISTRIBUTIONS 环境变量显式允许并重启。重复 ID 或不兼容 SDK 拒绝加载，禁止网页安装未知代码。配置通过 Pydantic 严格验证，持久化启用标记和配置。插件默认停用。

执行：管理员发起 preview 或 import；预览不写作品表，明确导入重新运行插件，通过 WorkInput 校验后由核心入库；重复编号跳过，归档资料保留。运行历史记录模式、版本、开始结束时间、输出数量、创建跳过及脱敏错误。同步执行 15 秒超时；异常回滚资料写入。进程突然停止可能留下 running 日志，持久化队列和恢复在 v0.4.0 处理。

插件运行进程不是沙箱，禁止加载未经审查的包，配置不存密钥。真实网络来源、调度、跨来源合并未实现。v1 不承诺跨版本的任意功能兼容，破坏性修改升级 SDK 主版本。

## 开发
参见 plugins/official/metadata-tools；创建独立 Python 包，依赖 javarchive-plugin-sdk>=1,<2，在 pyproject.toml 注册 [project.entry-points."javarchive.plugins"]，键与 Manifest.id 一致，值指向插件类。开发环境先安装 SDK，再安装插件和后端；容器部署通过审核后的构建配置安装。配置 schema 由 Pydantic 生成。不得从插件直接读写核心数据库。

## API
GET /api/v1/plugins；PUT /api/v1/plugins/{id}/config；POST /api/v1/plugins/{id}/run；GET /api/v1/plugins/{id}/runs。均需管理员会话。配置请求 {enabled,config}，运行请求 {mode,payload}。插件日志按页查询。当前 UI 仅支持配置、启停、预览、执行与日志。

## SDK 1.1（v0.3.1）
新增可选 ProviderCapabilities 和 ProviderRequest。能力明确声明 modes、fields、offline；旧插件仍可走原插件接口。来源中心只接受显式声明 offline=True 的已安装 provider。内置 Synthetic 支持 full、lookup，默认 full，旧空请求兼容。增量与补全仅保留枚举，未实现的能力不能声明或选择。见 source-profiles.md。

## SDK 1.2（v0.4.1）
ProviderRequest 增加可选 cursor，PluginResult 增加可选 next_cursor（各最多 500 字符，非空）。支持 incremental 的 provider 必须在成功结果中返回 next_cursor；有输出时不得与输入游标相同，无输出时可保持不变。旧插件可省略这些字段；核心不会对非增量来源传入 cursor。游标应是非秘密的不透明进度标记，绑定插件版本与配置。来源预览与插件中心直接运行不推进来源游标；仅后台成功事务推进。内置 Synthetic 的增量模式按 count 和 batch_size 分页离线合成样本。

## RC.3
内置 javarchive.authorized-json 为唯一新增在线 provider，由核心显式注册，不接受任意第三方网络插件。只从服务器登记的 HTTPS JSON 端点按别名读取；插件中心禁止直接运行，必须通过授权来源、预览或任务。SDK v1.2 既有游标契约保持不变。详见 authorized-json-feed.md。其他网络权限与隔离仍待 RC.5。

## SDK 1.3 / RC.5
Manifest 新增 min_core_version、max_core_version_exclusive（按目标核心 1.0.0 比较），kind 可为 exporter，network:approved-feed 仅内置授权 JSON provider 可声明；旧 Manifest 默认兼容。第三方安装版本的 manifest+发行包名/版本指纹须批准，版本变化令审批失效；内置插件保留默认信任但仍需启用。Exporter 输入 Records(works)，输出既有 PluginResult.works，禁止 import；核心 /plugins/{id}/export 分页读取最多100条未归档基础资料并传入插件，不包含私有记录、图片、别名或关联字典。不是完整备份。协议不提供数据库句柄或密钥。
