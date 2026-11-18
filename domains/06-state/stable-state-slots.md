---
id: "opt-stable-state-slots"
kind: "optimization"
status: "complete"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["chain-state-churn", "diag-state-maintenance", "impl-state-layout", "opt-host-device-overlap", "opt-cost-admission", "exp-qwen-report"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py"]
tags: ["state", "stable-slot", "batch-churn", "generation"]
---

# 稳定物理 state slot 与逻辑行映射

## 当前支持与入口选择

这是完整设计指导，目标模型的全路径间接寻址仍未验证。无 row→slot ABI 时先按[状态实施](../../implementations/model-specific/state-layout.md)完成 identity map 与全部读写清单；已有但未接入时迁移生命周期；已启用则只检查剩余维护字节和容量代价。[服务架构：Engine、Scheduler、Worker 与 Runner](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md) 明确 worker 必须保持 request IDs、位置和 cache 映射，为接线分工提供来源，不证明此稳定槽位设计已实现。[分页 KV](paged-kv.md)管理可增长 token 页，本卡管理请求递推状态，两者不可互相替代。

## 机制与适用

检索别名：稳定状态槽位、状态间接寻址、stable state slots、state indirection。

请求在其生命周期内使用稳定物理 state slot；计算 batch 的 logical row 可变化，通过不可变 step 映射寻址。
目标是消除仅为压紧活动 batch 而复制整个请求 state 的成本，不改变模型数学、token 边界和权重合批。
适用于大递推/卷积状态与显著 churn；状态小、无 churn 或 kernel 只支持紧凑行时，不预设收益。

## 前提与候选

先通过 [诊断](../../diagnostics/state-maintenance.md) 确认仍存在搬运，而不是重提已经完成的设备清零/重排。
候选 A 保留设备 gather/scatter reference；候选 B 为计算入口引入 row→slot，固定状态位置，只搬小 metadata。
如果不能让全部读写 kernel 一致使用映射，暂不启用 B；可隔离 metadata/ABI 设计作为前置工作，不能仅改 Host 索引。

## 不变量

- 同时存活请求独占可变 slot；slot+generation 识别复用代际，旧完成事件不能释放新租约。
- step 捕获的请求集合与映射固定到完成；后续 compaction 不能修改仍在使用的 map。
- 逻辑取消/EOS 后，只有所有访问排空，状态清零/初始化完成并可见，才允许新请求使用。
- state 与 KV 可以不同分配单位，但共同映射到同一请求和 token frontier。
- prefix 共享快照需独立引用/COW；不能将同一可变 slot 共享给不同后缀。

## 成本与组合

map 增加间接寻址、cache miss 和 ABI/编译维护；预留 slot 可能降低 HBM 容量。
与异步下发组合时，等待回收可能增加 slot 压力，因此还需基于最坏在途数做准入。
可先保留 logical row 合批，状态从 slot 读取，不把整个模型变成逐请求执行。

## 验证与否决

覆盖 A→B swap、循环置换、取消后早复用、旧 generation 完成、重复 release、跨 chunk 和连续 decode。
比较原 reference 的有效输出、所有可观察状态、未激活区和请求隔离；不能通过修改 golden 放行。
分别测稳定 batch 与高 churn：维护字节、次数、时间、设备图、TTFT/ITL、goodput 和峰值内存。
若间接访问或容量损失抵消搬运收益，或数值/资源/尾延迟门槛失败，拒绝或只在已验证场景选择 fallback。

## 证据边界

Qwen 报告 的设备重排收益不是本策略的验证。
此卡为完整设计指导，稳定槽位收益仍是假设；[实施](../../implementations/model-specific/state-layout.md) 与正式设备验证计划给出证明义务。

## 精确来源与剩余缺口

[服务架构：Engine、Scheduler、Worker 与 Runner](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md) 的 Worker/Executor 与 Scheduler/KV 分工支撑映射职责；[scheduler.py：SchedulerConfig 与 Scheduler](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py) 的 ScheduledRequest 与确认输出处理支撑 step 身份边界。历史 Qwen 附件仅为状态维护诊断依据，优化后源码未取得；不能从框架分页或报告设备重排推断稳定 slot kernel 已完成。原有设计及证据边界保持，不扩展为新设备/链路工作。
