---
id: "diag-kernel-bottleneck"
kind: "diagnostic"
status: "complete"
evidence_level: "source-reviewed"
related: ["diag-pypto-serving-profiling", "dom-kernels", "wf-kernel-optimization"]
tags: ["kernel", "critical-path", "task", "pmu", "simulator"]
---

# PyPTO Kernel 瓶颈诊断

## 进入条件

服务 trace 已经证明 device/operator 是关键路径，或独立 kernel 的热点、dispatch gap、资源压力和关键路径原因未知。局部 kernel 优化没有改善调用方时，也要从任务级 trace 重新开始。

## 证据层级

先读 compile report、正确性输出和正式 benchmark，再读 device swimlane、任务 start/end、FIN、dispatch、core placement、依赖、memory report 和 PMU。需要单 kernel 机制解释时再使用生成 IR、native code、simulator 或单次 device probe。

## 必须区分

- task duration sum、per-core union 和 complete device entry。
- producer completion/FIN、consumer ready/dispatch/start 和 core occupancy。
- 计算、搬运、依赖、Host submission、runtime metadata 和容量压力。
- logical work、padding work、实际 active rows、真实 trip count 和跨 rank skew。

## 输出

输出精确 task/source occurrence、关键路径贡献、preceding stall、资源或 pipe 证据、选中的 domain card、预计影响和反例。缺少字段保留 unknown，不能将未采集的 device timing 填为零。
