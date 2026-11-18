---
id: "impl-resident-buffers"
kind: "implementation"
status: "linked"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-buffer-lifetime", "opt-persistent-metadata"]
sources: ["references/source-registry.md#src-serving", "references/source-registry.md#src-pypto"]
tags: ["pypto"]
---

# 常驻 buffer 与内容版本

## 已有机制与实施边界

StaticDeviceTensor 指针键缓存不追踪内容；变化输入不能只标 static。区分已分配、已初始化、可见、在途读者和可复用。

## 使用与缺口

先读取关联来源匹配版本；未给出完整接线和运行验证的内容保持 linked。改变数据生命周期、ABI 或同步需独立回归。
