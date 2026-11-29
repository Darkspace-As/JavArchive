# 高级检索 v0.5.0
POST /api/v1/search/works {filters,limit,offset} 返回 {total,works}，管理员会话。Filters 支持 q、mode、namespace、identifier、people_id、tag_id、studio_id、publisher_id、series_id、source_id、date_from/to、duration_min/max、include_archived、missing、sort、ref_kind/ref_id。不同筛选条件 AND；关键词覆盖编号、标题、说明、人员和标签（OR）。规范编号精确匹配使用 NFKC/casefold；文本子串依赖数据库大小写规则，不保证全部 Unicode 等价匹配。PostgreSQL fulltext 使用 simple 字典的 plainto_tsquery 与 GIN，不包含中文/日文专用分词、翻译或模糊别名。SQLite 全文模式降级为词项子串 AND。按日期排序空值最后，UUID 平局顺序；offset 分页在并发写入时不保证快照一致。总数和列表为独立查询。旧 /works 和导出采用同一批量读取工具，避免逐条读取关联。高级查询常规页含计数及 ID 查询与三次批量读取，空页更少。
GET /api/v1/search/calendar?start=YYYY-MM-DD&end=YYYY-MM-DD 最多366天，按发行日期聚合未归档记录。前端选择日期应用筛选。
本机保存条件及历史限20条；历史默认关闭，手动搜索时可选择记录，不上传历史集合。仅本机浏览器可见。尚无独立别名索引、跨语言词典或服务端历史。
索引迁移0009：发行/更新/创建排序、外键筛选、编号及 PostgreSQL simple GIN。包含 OR 的多字段查询不保证使用 GIN；子串检索可能全表扫描，待基准确认。

隔离 SQLite 十万行基准发现子串查询明显慢于精确/日期查询。实际 PostgreSQL 性能需运行 backend/scripts/benchmark_search.py，不能将 SQLite 结果视为生产基准。
