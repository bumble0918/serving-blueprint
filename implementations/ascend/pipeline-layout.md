---
id: "impl-ascend-pipeline"
kind: "implementation"
status: "linked"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-m02", "opt-m05", "opt-m07"]
sources: ["references/source-registry.md#src-pto-isa", "references/source-registry.md#src-ptoas", "references/source-registry.md#src-lib"]
tags: ["ascend"]
---

# 硬件流水与布局

## 已有机制与实施边界

A2/A3/A5 约束按目标核查，记录物理字节和活跃缓冲。MTE/Cube/Vector busy 不能相加当延迟；核内仿真只解释所构造负载。具体硬件参数尚待逐平台补充。

## 使用与缺口

先读取关联来源匹配版本；未给出完整接线和运行验证的内容保持 linked。改变数据生命周期、ABI 或同步需独立回归。
