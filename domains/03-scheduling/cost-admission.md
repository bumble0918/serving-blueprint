---
id: "opt-cost-admission"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-scheduling", "opt-paged-kv", "opt-memory-pooling", "opt-deadline-fairness", "opt-speculative-length"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/memory/kv_cache.py"]
tags: ["scheduling", "cost-admission"]
---

# 按状态、Token 与峰值成本准入及恢复

## 改动与适用

before 仅按请求数准入，相同并发在长上下文时 OOM 或反复抢占；after 同时核算 KV 增长、state slot、临时区与在途租约，在容量内接受/等待/拒绝。适用于 HBM 高水位和混合长度；分配碎片或泄漏先诊断，不能用更低并发掩盖生命周期错误。

## 支持与接入

[scheduler.py：SchedulerConfig 与 Scheduler](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py) 已有 request/token/seq 上限、分组 KV 分配和 _preempt_lowest_priority；[kv_cache.py：KvCacheManager](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/memory/kv_cache.py) 提供物理页容量与 can_ensure_group_blocks。框架已实现部分准入，尚不能据此推断包含你的递推状态、workspace 或未来投机预留。先把 runner 启动后实际容量报告给 scheduler；缺某资源预算时加显式容量账，而非虚构统一 HBM 百分比开关。

## 实施与调节

分别记常驻权重/池、每请求状态、每 step 临时峰值与在途占用；按最大允许生成长度或合同规定的增长策略保留空间。分组/分区池不可只看全局 free：某一必需 group 无页即不能准入。超限明确选择排队、拒绝或已支持的抢占重算，输出一致错误并限制重试。

已有重算不能重构任意状态。该 pin 排除 constrained、外部 cache reservation、hold 等请求作为抢占牺牲者；新增恢复策略必须重建 token frontier、模型状态和 grammar，且旧在途输出不得应用到新生命周期。取消/超时不自动释放设备正在访问的页。

## 验证与退出

固定相同到达 trace 扫上下文/输出长度和容量边界，覆盖无可抢占对象、分区局部耗尽、投机预留、取消与旧结果。观测拒绝率、排队年龄、抢占次数/重算 token、HBM 峰值、goodput 与尾延迟，失败请求留在分母。若反复抢占而无进展，拒绝/降并发而非无限循环；资源账与实际峰值不符则停止晋级并修预算。

## 精确来源与缺口

上述固定源码的 schedule、_try_allocate_request_blocks、_preempt_lowest_priority 支撑当前边界。swap/offload 不是此处已实现能力；完整模型 workspace/state 估算与错误排空协议须按目标 runner 补齐。
