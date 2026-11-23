---
id: "impl-ascend-device-profiling"
kind: "implementation"
status: "linked"
evidence_level: "source-reviewed"
related: ["diag-pypto-serving-profiling", "diag-kernel-bottleneck", "dom-kernels"]
tags: ["ascend", "pmu", "device", "profiler"]
---

# Ascend Device Profiling

根据当前安装的 profiler 和 driver 选择 device whole-graph、operator、PMU 或 simulator 采集。确认 domain、counter、frequency、rank、invocation、epoch 和 clock mapping。采集层级增加的 Host/Device 开销要记录，并与 clean benchmark 分开。

device counter 只能在有匹配 identity 和时钟证据时与 Host 或 serving span 关联。没有校准时保留分离 view。PMU busy、simulator cycle、理想调度和 task sum 都是机制证据，不能直接作为服务 acceptance。
