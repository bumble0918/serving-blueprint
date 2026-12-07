# Prefill 分块流水与复用

## 触发条件

长 Prefill 的设备关键路径出现重复读权重、重复准备页或搬运与计算串行。先记录调度器给出的实际 chunk 形状、历史长度、有效行与 Mixed 组成。 [Kernel 关键路径](../../skills/opt-pypto-kernel/001-trace-bottleneck-analysis/SKILL.md)

## 对照设计

1. 沿生成任务定位每块的生产者、消费者和最后一次读取。检查相邻块的权重、页数据或中间结果是否可复用，保留必要的 mask、量化与舍入边界。
2. 选择一个跨块交接做双缓冲或提前加载。显式维护槽位所有权和读写依赖，记录新增片上空间、全局内存流量、调度同步和尾块成本。
3. 先用真实权重及固定输入验证完整块、短尾和跨页。再回放单请求、多请求和 Mixed 中实际命中的形状。保持调度 chunk 可变，并覆盖后续 Decode 的状态消费。

## 观察与判断

单一纯 Prefill 形状的收益可能在小尾块或 Mixed 中消失。根据关键路径确认等待是否减少，核对生成代码是否保留预期的搬运和依赖。若新增缓冲导致溢出、重载或串行等待，需要重新安排生命周期。用热整模 STRACE 对照整轮时间，必要时采集 chip 泳道解释机制。 [流水与双缓冲](../../skills/opt-pypto-kernel/009-pipeline-buffering/SKILL.md) · [依赖图](../../skills/opt-pypto-kernel/016-dependency-graph/SKILL.md)
