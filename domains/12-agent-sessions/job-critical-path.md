---
id: "opt-job-critical-path"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-critical-path-attribution", "opt-tool-wait-retention", "opt-fork-prefix", "opt-deadline-fairness"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/profile.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/tool-calling.md"]
tags: ["agent-sessions", "job", "critical-path", "goodput"]
---

# 围绕 Agent 任务 DAG 调度和优化关键调用


## 具体改动与适用

把只按单次模型 tokens/s 选候选，改为追踪 job→model call/tool call 的依赖，减少决定 job 完成的等待与无用分支工作。
这是跨调用调度与目标选择方法；提高单卡计算速度不一定缩短工具主导的任务。
适用于多轮、并行工具、fork/join/race 的 Agent。单次生成任务可复用[请求关键路径方法](../01-measurement/critical-path-attribution.md)，无需额外 job 系统。

## 从没有到可观测

给 job、call、branch 与 parent edge 稳定身份，记录就绪、排队、首 token、末 token、工具开始/完成、重试、取消和最终任务判定。
跨服务时钟未校准时用因果边和本地持续时间，不直接相减两个机器时间戳；保留客户端接收与工具外部时间。
任务成功由独立任务 verifier/业务规则判断，模型正常结束不代表成功。

## 优化步骤与策略

1. 以 trace 重建 DAG，区分顺序依赖、并行可重叠区和 join；找出最终结果等待的调用及其可消除时间。
2. 若关键调用被同 job 的大量非关键分支挤占，可在不改变任务算法前提下，按 job deadline/阶段预算给资源；限制每 job 活跃分支和上下文驻留。
3. 对真正独立的 tool/model calls 允许有界并行；依赖工具结果的 prompt 不能提前计算。取消已无用途的调用，保留有用 prefix。
4. 将模型候选放回相同 job 输入、工具行为和随机策略中对照，冻结停止条件与质量；改变搜索宽度/质量需另列候选，不能归因于 serving 优化。
5. 若改善来自工具缓存/并发，单独归档边界，避免回写成 kernel 性能结论。

## 验证与退出

覆盖慢工具、工具错误、分支竞速、重试、取消和恢复突发；不以丢弃困难 job 提升平均完成时间。
报告成功 job/s、成功率、job P50/尾部延迟、每成功 job 设备/CPU/网络成本，同时保留 TTFT/ITL 和未完成任务。
若只缩短非关键模型段，结论限制为局部收益；策略改善均值却破坏公平/任务成功门槛则拒绝。
没有 job trace 时明确只能做调用级判断，不能根据 token benchmark 外推 Agent 用户体验。

## 精确来源与剩余缺口

- [Serving profile](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/profile.md)：服务/worker 本地采集入口，不能单独覆盖外部工具和完整 job。
- [Serving tool calling](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/tool-calling.md)：工具回合语义；job DAG、跨系统 trace 与最终成功判定需要任务方接入。
本卡提出的 job 调度器未在本轮实现，避免把本库方法指导写成已存在产品能力。
