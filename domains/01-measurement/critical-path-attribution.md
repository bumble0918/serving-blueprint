---
id: "opt-critical-path-attribution"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-measurement", "diag-decode-idle", "diag-state-maintenance", "opt-task-granularity", "opt-job-critical-path"]
sources: ["https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/dependency-and-scheduling.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/profile.md"]
tags: ["measurement", "critical-path-attribution"]
---

# 按请求关键路径归因与选取探针

## 用途与适用

这是诊断方法，不是独立提速机制。before 将并发算子、Host wait 和多 rank 时间直接累加；after 用同一请求或 step 的依赖图确定决定完成的路径，同时辨认资源争用。适用于热点变快但服务无收益、设备气泡或多 rank 偏斜；没有完整身份和时间边界时只能提出下一项测量。

## 支持状态与接入

Simpler/lib 已有依赖与 trace 分析资料，服务也有 Profile；是否在目标 Runner 热路径启用、是否覆盖全部 rank 尚待确认。缺采集时先在 ready、prepare、submit、完成发布、采样/输出与回收处关联 dispatch/request ID，避免逐元素日志。已有 capture 先校验完整性，再用最小扰动工具；已开启诊断仍需独立关闭诊断计时。

## 具体动作

1. 从用户完成事件逆向连接生产者，区分排队、Host 准备、提交准入、设备计算/通信、回读和输出；跨 rank 保留消息/epoch 与时钟校准。
2. 校验 dropped/overflow、任务名到源码映射、rank 覆盖及采集起止；不能把未采到的区间算成设备空闲。
3. 对一项假设选隔离探针：例如持有相同有效 batch 只改变 metadata 准备，或观察同消息不同 rank 的到达时间。Host 阻塞可能在等设备，设备 busy 可能是填充/同步。
4. 计算暴露在关键路径的时间而非所有泳道之和；重叠收益最多覆盖暴露部分，通信和带宽争用可能让原来非关键路径变关键。

## 验证与退出

诊断产物写原因、反证、置信度与可消除区间。局部耗时下降后，用同合同正式窗口检验 ITL/TTFT/goodput；若路径迁移或诊断本身改变异步行为，重新归因。事件不全、时钟失配时输出未决，不直接修改同步或删依赖。

## 精确来源与缺口

[依赖与调度：捕获校验和关键路径](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/dependency-and-scheduling.md) 的 capture validation、identity chain、critical path 章节支撑上述分析；[服务 Profile：采集边界与在线请求](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/profile.md) 给服务采集入口。工具产物只覆盖其捕获范围，不能由单张图证明稳态尾延迟或故障恢复。
