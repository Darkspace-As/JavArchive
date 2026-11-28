# ADR-0001: 技术栈与部署
状态：Accepted

选择 Python 3.12 + FastAPI、React + TypeScript、PostgreSQL、Docker Compose，优先模块化单体。原因：数据处理和插件生态、类型契约、关系数据一致性、可自托管。初始不引入 Redis、微服务或独立搜索集群。待实际规模和性能验证后再评估。
