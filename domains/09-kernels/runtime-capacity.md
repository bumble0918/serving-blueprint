---
id: "opt-runtime-capacity"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'capacity', 'heap', 'metadata']
---

# Runtime Capacity

## 适用条件

heap、task slot、dependency entry、TensorMap、launch metadata、retirement tail 或 timeout 出现资源压力证据时使用。

## 需要观察的事实

记录第一个因果错误、每类容量分母、峰值、live set、retirement、DFX overhead 和受影响 invocation。区分容量耗尽、依赖循环、设备故障和超时传播。

## 候选动作和实验设计

分别试减少 live scratch、任务数量、dependency edge、metadata、launch size 或 worker cap。每轮只改变一种资源，先 compile/resource-screen，再测 device 和 complete entry。保留原始资源峰值和失败日志。

## 正确性和状态验证

覆盖小/中/大工作量、最大 batch、长上下文、重复 invocation、并发 rank、失败恢复和边界容量。容量成功后仍要验证性能和输出。

## 代价、反例和退出条件

只把错误变成成功、增加容量或改变 timeout 不能当作优化。若完整 metric 无收益，记录 capacity-only 结果。

## 实验矩阵

对每个资源单独增加工作量直到失败，建立 capacity 曲线，再测试候选减少该资源后的最大可运行范围和 latency。不能只记录成功/失败二值。

## 相邻方法边界

容量问题不自动等于性能问题。若资源足够但关键路径仍有 gap，转 M14/M15；若 scratch 是主因，转 M16/M22。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
