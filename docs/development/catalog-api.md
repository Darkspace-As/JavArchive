# 资料 API
通过本机 http://127.0.0.1:8080/api/docs 操作，前缀 /api/v1。

- GET/POST /references/{kind}：六种字典，kind 为 people、studios、publishers、series、tags、sources。
- GET/PUT/DELETE /references/{kind}/{id}：读取、改名、删除未引用字典。
- GET/POST /works；GET/PUT/DELETE /works/{id}；POST /works/{id}/restore。
- GET /works/{id}/history：操作历史。
- POST /import/json：application/json，{"works":[{"namespace":"test","identifier":"001","title":"Synthetic fixture"}]}。
- POST /import/csv：text/csv，至少 namespace,identifier,title 三列，最多 500 条；完整列名见导出。people_ids、tag_ids 为 JSON 数组单元格，日期 ISO 格式。CSV 导出对公式样式字符串加单引号，导入去除一层前缀，手写 CSV 中需要保留首个单引号时写两次。
- GET /export/json、/export/csv：limit 1–500，offset 分页，仅未归档作品，JSON 可回导。
- GET /works 支持 limit、offset、include_archived；按 UUID 稳定排序，分页期间避免并发修改。

PUT 为整条替换。400 系列错误不返回数据库细节；未知关联 422，重复或约束冲突 409，未找到 404。当前仅本机、需要管理员登录，不得公网部署。完整 UI、主动采集和插件不在本版本。

## v0.2.0
POST /auth/login 接收 username 与 password；GET /auth/me 检查会话，POST /auth/logout 注销。除健康检查、登录及接口描述外，资料接口均需会话 Cookie。GET /stats 返回真实计数。GET /works 新增 q、ref_kind 与 ref_id（后两者同时提供）；字典列表新增 q。禁止跨站写入。


## 作品视图与在线预览

GET /api/v1/works 支持可选 shelf=recent、favorite、rated、viewed、planned。分别按资料更新时间、收藏状态、个人评分、实际观看日期、想看状态查询。先筛选后分页，沿用 q、limit、offset、ref_kind 与 ref_id。不传 shelf 保留既有排序。

TVmaze 来源在 /api/v1/source-profiles/{id}/preview 使用 POST JSON 的 identifier 输入片名或编号。POST /api/v1/tasks 仅接受 source_id 和选定的数字 identifier。GET /api/v1/tasks/{id} 获取任务结果。[来源和限制](../plugins/sources-live.md)。所有接口须登录。
