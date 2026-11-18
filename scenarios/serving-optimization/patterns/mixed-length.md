---
id: "scn-mixed-length"
kind: "scenario"
status: "linked"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-prefill-budget", "opt-shape-buckets"]
sources: ["references/source-registry.md#src-playground", "references/source-registry.md#src-qwen-report"]
tags: ["mixed-length"]
---

# 长短混合流量

## 场景合同

以开放到达或固定 trace 注入长 prefill，记录已有 decode 尾延迟和 TTFT。
记录模型/权重、模板、sampling、EOS、输入/输出分布、到达模式、并发、缓存、设备与版本。
目标为质量与资源约束内的 TTFT/ITL/任务完成或 goodput，不能只填写 tokens/s。

## 使用与缺口

先调用关联诊断，证明瓶颈再选卡。目录名称不是候选执行授权。
现阶段为场景描述和候选路由；具体负载需由任务填写，不把示例强制为生产流量。
