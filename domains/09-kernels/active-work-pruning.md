---
id: "opt-active-work-pruning"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'active-work', 'ragged', 'pruning']
---

# Active Work Pruning

## 适用条件

capacity 远大于 active rows、稀疏 block 大量无效或某个 size regime 退化时使用。

## 需要观察的事实

确定 authoritative valid offset、visible length、active row、valid block count 和 padding ownership。不要用 capacity、模型名称或 profiling 默认推断有效工作。

## 候选动作和实验设计

在原路径、predicate、valid-extent loop 和按 shape fallback 中选择。确保 inactive rows 的 output、state、mask、QKV 或 scale 被正确清理或不会被消费者读取。记录省下的 work/bytes、predicate、branch、tail 和完整 entry。

## 正确性和状态验证

覆盖 zero/one/max active、非零 offset、非整块、长短混合、prefix hit/miss、空 batch、poison inactive 区、重复调用和状态复用。

## 代价、反例和退出条件

predicate 成本超过省下的 work、shape guard 错误或 state 未清理时拒绝。保留大 occupancy 和低 occupancy 的不同路由。

## 实验矩阵

用 occupancy 从 0、1、低、中到接近 capacity 的矩阵测试 guard。分别测省下的 work、predicate、padding、状态清理和完整请求，不能只选高 occupancy 展示收益。

## 相邻方法边界

M20 删除无效工作，M04 调整 worker 粒度，服务调度的 active set 属于 domains/03-scheduling。边界变化时必须保留 fallback。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
