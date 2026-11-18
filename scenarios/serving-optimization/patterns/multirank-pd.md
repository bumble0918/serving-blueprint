---
id: "scn-multirank-pd"
kind: "scenario"
status: "linked"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-pd-balance", "opt-comm-overlap"]
sources: ["references/source-registry.md#src-playground", "references/source-registry.md#src-qwen-report"]
tags: ["multirank-pd"]
---

# 多卡与 PD

## 场景合同

固定两侧 topology 与所有资源分母，保留每 rank 及传输失败情况。
记录模型/权重、模板、sampling、EOS、输入/输出分布、到达模式、并发、缓存、设备与版本。
目标为质量与资源约束内的 TTFT/ITL/任务完成或 goodput，不能只填写 tokens/s。

## 使用与缺口

先调用关联诊断，证明瓶颈再选卡。目录名称不是候选执行授权。
现阶段为场景描述和候选路由；具体负载需由任务填写，不把示例强制为生产流量。
