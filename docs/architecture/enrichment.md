# RC.4 资料增强与搜索

0012_enrichment 新增四表：works_aliases、people_aliases、studios_aliases、work_covers。别名与来源更新分离，每实体最多30个，NFKC/casefold 规范化去重，语言 und/zh-CN/en/ja。PUT 整组保存，原始名称不变。人员及制作商字典查询支持别名。作品检索支持本身及关联人员/制作商别名。

管理员主动导入合法授权的非露骨 JPEG/PNG（1MB/400万像素），Pillow 解码、缩至800×1200范围、重新编码 JPEG 去除元数据；每作品一张，保存在数据库，与备份一起恢复。仅管理员同源 API 访问，no-store、无外部 URL、无离线缓存。上传须填写授权说明，不能证明权属或内容审核。列表批量获取封面 ID，懒加载图片；不做外部图片抓取、持久 CDN/网络缓存、封面自动同步或相册。原有 JSON/CSV 不含别名/封面。

搜索新增 PostgreSQL pg_trgm 模糊标题与作品别名匹配（SQLite 退化为子串）、GIN trigram 索引；相关性排序先精确编号、标题、作品别名、编号前缀，再稳定 UUID；并非学习型排名。建议最多8个作品，手动触发。分页仍 offset。新增独立10万条合成数据基准演练，测 exact、substring、fulltext、fuzzy、date 的 count+page p95，记录实际 CI 日志。阈值目标不是已达到成绩，不包含真实用户并发、图片传输、首页及批量导入延迟。50万/100万测试和进一步性能调优待完成。
