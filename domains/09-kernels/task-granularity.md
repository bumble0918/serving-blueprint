---
id: "opt-task-granularity"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels", "opt-dependency-scope", "opt-host-device-overlap"]
sources: ["https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/performance-tuning.md", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/dependency-and-scheduling.md#speculative-early-dispatch", "references/artifacts.md#perf-methods"]
tags: ["kernels", "m04", "worker-pool", "spmd", "dispatch", "completion"]
---

# 任务粒度与 Worker 完成边界

来源方法编号：M04；原始方法资料的获取和版本登记待后续补充。不同来源的同源重述不构成两份独立性能证据。


## 改动对象与可用入口

改动前，每个小 row/head/tile 一个逻辑 block，或者一个巨核独占大量工作；改动后，用有限 worker 跨步遍历独立项，或拆过粗任务暴露并行。适用 RoPE、gather/decode、metadata/quant、独立 head groups。先读时间线确认 ready queue/dispatch 是瓶颈；核心等数据与 AICPU 忙派发是不同问题。原方法强调 `pl.spmd(N)` 是一个含 N 逻辑 block 的 group submission，减少 blocks 不等于减少 Host/group submissions。

## 修改与有限试验

给每项建立唯一 owner，例如 worker w 处理 w、w+W…，先用可用引擎数、有效工作量和每项资源估 W，分别试原粒度、一个有依据的 cap、邻近 cap；Vector-only 与 mixed Cube/Vector 的 cap 分开。保留尾项完整覆盖、依赖和 co-start/barrier 参与者。worker 体内不能因无工作提前跳过全体必达同步。大的不规则工作可按请求 cohort 拆，给 cohort 独立 selected/index buffers，并在公共完成输出前 join 每个 final writer；独立子图不自动等于实际 overlap。

复用预处理后再试 worker 粒度，原来的每项成本已改变。调度局部 probe 的 producer span 变短或变长，都不能代替完整 entry 时间。若检查 early staging，保留所有 predecessor，包括无数据的 WAIT marker，不能删依赖制造重叠；导出的无路径子图也不证明完整图无依赖。

## 特有验证、观测与退出

覆盖工作量小于 W、不能整除 W、batch 增减、空任务和重复 runtime；每个输出只写一次，完成 token 必须跟接一个真实消费者，防止只等最后 KV reader 而遗留其他共享资源。观察物理 dispatch/completion、group 数、每 worker 工作量、最晚完成与 scratch，不能只计源代码循环。小 shape 空 worker 或 cap 太小会回归，应保留按工作量的原策略。

原方法还收录 A5 completion cache-maintenance/terminal-credit batching，属于需架构一致性证明和 native reset/error/reuse 控制的 runtime 研究；本卡不把它转成删 barrier/通知的通用步骤，也不要求本轮修改 runtime。

## 来源与证据边界

原方法 M04 初始为联合结果，后续有单独 query-RoPE cap 与 cohort 的案例证据，常数与独立增益均不转移到目标。[Performance Tuning / L2 tuning rules 1–3、7](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/performance-tuning.md) 支撑顺序/并行循环及 SPMD 调整；[Dependencies and Scheduling / Speculative early dispatch](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/dependency-and-scheduling.md#speculative-early-dispatch) 支撑前驱和可观测性边界。完成数减少不构成本卡的服务收益结论。
