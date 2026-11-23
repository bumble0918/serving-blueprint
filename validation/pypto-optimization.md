---
id: "val-pypto-optimization"
kind: "validation"
status: "complete"
evidence_level: "source-reviewed"
related: ["wf-pypto-optimization", "wf-kernel-optimization", "diag-kernel-bottleneck"]
tags: ["correctness", "performance", "kernel", "evidence"]
---

# PyPTO 优化验收

## Correctness

执行任务原始 gate，并增加改变边界的窄 probe。覆盖零/一/最大 active extent、tail、nonzero offset、scale/packing group、特殊值、tie、重复调用、状态续接、取消、失败、资源回收和 fallback。reference、容差和输入不因候选而修改。

## Performance

baseline/candidate 使用同一设备、输入、状态、环境、warmup、rounds、统计量和计时边界。记录完整 operator/device entry、Host call、task union、资源峰值、成功/失败和噪声。stage-only、compile-only、simulator、单次计时和局部 task 收益单独标记。

## 结论

通过 correctness、性能、资源和覆盖后才可 `adopted`。correctness failure 为 `rejected` 或 `rolled-back`。样本不足、capture 不完整、统计口径不一致或收益处于噪声范围为 `inconclusive`。设备或环境不可用为 `unfinished` 或 `not-applicable`，不能写成平台极限。
