---
id: "wf-optimization-cycle"
kind: "workflow"
status: "linked"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["diagnostic-index", "domain-index", "implementation-index"]
sources: ["references/source-registry.md#src-playground", "references/source-registry.md#src-perf", "references/source-registry.md#src-qwen-report"]
tags: []
---

# 服务优化循环

## 规程

冻结服务合同 → 诊断瓶颈 → 选择少量方法 → 确认版本能力 → 隔离候选 → 局部正确性 → 干净端到端对照 → 接受/拒绝 → 知识草稿。不得由候选修改 reference 或验收门槛。

## 产出

保留命令与退出状态、合同摘要、来源版本、假设、改动和证据位置；不足时明确未完成。此处提供领域顺序，执行由任务选择的执行器承担。

选择卡片后、实施前按 反馈工作流建立记录；冻结对照与判定合同再测量。无收益、失败、不适用和未完成也要结案或保留未完成原因。实验观察、采用决定和知识回写各自留痕。
