# 第二轮当前验收

对应 feat/codex-usable-app 上包含此表的提交。完整提交标识以 [PR #2 的提交列表](https://github.com/Darkspace-As/JavArchive/pull/2/commits) 为准。历史结果分列在 [上一轮记录](../devlog/usable-app.md) 和 [发布门槛](release-acceptance.md)。

- Apple 构建、签名、模拟器、设备和升级待验。已提供[安装及证据步骤](device-beta.md)。
- Actions 计费阻塞，未运行构建。未发布 IPA 或稳定版。

- [Docker 与在线共享](docker-assurance.md) 已在隔离环境通过，手机私网尚未建立。双设备和用户服务器待验收。[隔离规则](../adr/0004-online-and-device.md)
- 后端 72、运维 43 通过。Pillow 13.0.0 的 CVE-2026-137940 未修复，审计保留阻断。
- [本机 v3 迁移、4 组容量与加密恢复](local-capacity.md) Linux 核心通过。iOS 文件选择、取消和独立设备恢复待验。
