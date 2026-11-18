---
id: "opt-continuous-batching"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-scheduling", "opt-layer-batching", "opt-prefill-budget", "opt-paged-kv", "opt-cost-admission"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md"]
tags: ["scheduling", "continuous-batching"]
---

# 连续批处理与迭代请求生命周期

## 改动与适用

before 等整批请求全部结束才补位，或逐请求跑完整模型；after 每轮按 ready 请求与 token/KV 预算组 batch，完成者退出、新请求进入，模型仍按有效 batch 合批。长度差异大、存在 churn 且设备有可利用容量时适用；模型仅支持固定紧凑状态时先补映射/重排，不能只改队列。

## 当前支持与进入点

固定版本 [scheduler.py：SchedulerConfig 与 Scheduler](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py) 的 Scheduler 已声明 continuous batching、chunked prefill 与 preemption；[服务架构：Engine、Scheduler、Worker 与 Runner](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md) 列 _try_dispatch_step、_build_step_command、_process_step_output 以及 worker 的 P/D batch 构造。这是框架已有能力，目标模型是否已接好还须核查。若已使用，直接分析有效 batch/补位等待；未接线将 scheduler 输出接到真实 runner；无 scheduler 的服务才按下述职责迁移。

## 实施与调节

1. 建每请求 waiting/running/finished 与计算 token frontier，按一次 iteration 捕获 request IDs、token positions、长度、KV 表与状态映射快照。
2. worker 用有效行批次运行，返回与该快照对应的结果；引擎提交结果后处理 EOS/stop/取消并补位，避免以返回顺序推导请求身份。
3. 联合配置实际 request/token 上限与 runner 支持 shape；homogeneous P/D 模型分波轮换，不强行混成一张图。逐请求模型循环的向量化归[模型合批](../07-model-execution/layer-batching.md)。
4. 异步 pipeline 属于独立能力；先同步连续批处理正确，再核对占位 token、terminal prefill 屏障和旧结果丢弃。不要把固定深度源码限制推广到任意深度。

## 验证与退出

用不同到达时间和输出长度、单长请求夹短请求、连续加入/退出、取消及容量耗尽 trace，检查无丢 token、无行串扰、无重复调度与释放。观测有效 batch、padding、补位空洞、TTFT/ITL、公平和峰值内存；吞吐增加但长请求饥饿或尾延迟越界即缩预算或恢复 reference。

## 精确来源与缺口

上述源码支撑框架机制；SchedulerConfig、schedule、update_from_output 是核查入口，模型实际 kernel ABI 和工作线程生命周期仍需按当前 runner 验证。本卡不声称增加并发必然提速。
