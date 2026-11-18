---
id: "opt-prefill-budget"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-scheduling", "opt-continuous-batching", "opt-shape-buckets", "opt-context-policy"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md"]
tags: ["scheduling", "prefill-budget"]
---

# 分块 Prefill 引入与 Decode SLO 预算

## 改动与适用

before 一个长 prompt 独占完整 prefill 区间，已有 decode 等待；after 在模型支持的 token 边界续算 prompt，将每次 prefill 工作限制为有限 chunk，并让 decode 获得服务。仅调整 token 上限不足以引入此能力；模型不支持状态续接、kernel 只允许整 prompt 时应先实现或保留整段路径。

## 支持与使能

[scheduler.py：SchedulerConfig 与 Scheduler](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py) 已有 enable_chunk_prefill、long_prefill_token_threshold、prefill_chunk_size_choices、max_prefill_tokens_per_request，以及对投机组合的支持检查。这些是内部 SchedulerConfig 字段，不表示同名 CLI 存在。先追配置构造到实际模型能力；已启用则测 chunk 是否真正切开，已有未启用只在合法 choice 内接通；缺实现要补 worker/runner 的跨 chunk 位置、KV 和递推状态 frontier。

## 改动与调节

1. 同一 prompt 拆 chunk，保持原 token 顺序、绝对位置、mask/历史长度和所有模型状态；中间 chunk 不应采样，完成 prompt 的 chunk 才产生首 token。
2. scheduler 每轮以 token 和实测时间成本控制 prefill，保留 decode 预算与长 prompt 进度；对 requires_homogeneous_prefill_decode 的路径使用分波轮换，不假设混图支持。
3. 编译/预热有限合法 chunk 变体，尾块带有效 token 数；把 padding、重复 metadata、额外 dispatch 和 KV 增长计入成本。
4. 依开放到达混合负载调 chunk/轮换预算，不只优化长 prefill 吞吐；投机与 prefix 恢复要单独检查缓存边界和能力限制。

## 验证与退出

与整 prompt reference 比 logits/输出及 chunk 后全部可观察状态，覆盖尾块、命中 prefix 后短后缀、递推模型与取消。记录新请求 TTFT、已有 decode ITL、长请求完成、公平、每 chunk 设备时间和编译/内存代价。若数学续接不等价、长请求饥饿或小 chunk 开销抵消收益，恢复合法大 chunk/整段路径。

## 精确来源与缺口

固定 scheduler 的 _prefill_chunk_limit、_requires_single_prefill_dispatch、_limit_scheduled_tokens 支撑分块与拒绝逻辑；[模型接入：Executor/Runner 合同](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md) 支撑模型侧接线职责。具体模型合法 chunk 集合和状态支持不能由框架默认值推断。
