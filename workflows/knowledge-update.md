---
id: "wf-knowledge-update"
kind: "workflow"
status: "linked"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["source-index", "experiment-index"]
sources: ["references/source-registry.md#src-playground", "references/source-registry.md#src-perf", "references/source-registry.md#src-qwen-report"]
tags: []
---

# 知识回写与去重

## 规程

候选固定快照；新发现先留下带版本证据的草稿，由领域维护者合并到已有机制。区分报告结果、局部效果与服务效果，记录 supersedes、反例和复查条件。

## 产出

保留命令与退出状态、合同摘要、来源版本、假设、改动和证据位置；不足时明确未完成。此处提供领域顺序，执行由任务选择的执行器承担。

## 使用反馈入口

按 [反馈工作流](../feedback/README.md)建立每次尝试的记录，使用本地 begin → attach → validate → export；使用者审查后手工回传。维护者 receive → group/report → review，保留冲突及失败记录，再决定卡片修订。

反馈包记录具体实验；本页规定知识回写责任。实验导出不等于已接收，协议校验不等于设备复现，review 不直接修改卡片。
