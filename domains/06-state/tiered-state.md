---
id: "opt-tiered-state"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-state", "opt-tool-wait-retention", "opt-transfer-overlap", "opt-cost-admission"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/memory/kv_cache.py", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/pd-disaggregation.md"]
tags: ["state", "tiered-state"]
---

# 分层状态放置、预取、重算与丢弃

## 条件与改动

可选高级机制。before 冷会话/KV 长驻 HBM 挤出有效并发，或高水位反复重算；after 按恢复收益在 HBM、Host/远程层、重算或丢弃中选择，并有界预取。仅当节省的容量能换取 SLO 内有效工作时值得引入；低带宽、短等待或恢复代价高时下沉可能更差。

## 支持状态

分页池与 prefix 管理已在固定 serving 源码中出现；材料没有证明通用 GPU/NPU→Host/远程 KV offload、prefetch 后端或混合模型完整迁移。已有后端先核查实际启用；无实现需先补 copy、布局转换、内容版本、lease 与恢复协议，不虚构 offload 开关。重算也只可用于能从已知 token/状态重建的模型路径。

## 引入与调节

为每请求/缓存记录模型身份、已提交 frontier、KV 与其他状态组件、位置/页表、源/目标版本和传输句柄。先只迁移无在途写者的冷状态，保留源至目标完整且可见；恢复时分配目标页并原子切换映射，禁止半迁移状态进入 decode。失败/超时隔离未确定副本，不能同时当两个可写权威。

用预计恢复概率、等待时长、字节、迁移带宽和重算时间比较驻留/下沉/丢弃；没有准确预测也应保留保守固定策略。预取只占有限容量和传输额度，取消/未恢复计入浪费；与[传输重叠](../05-memory/transfer-overlap.md)共用带宽预算，防止恢复洪峰阻塞活跃 decode。压缩、低精度或有损丢弃另属质量合同，不能夹带为无损迁移。

## 验证与退出

覆盖等待后恢复、恢复突发、迁移中取消、传输失败、旧版本迟到、容量耗尽、跨 chunk/滚动状态和长会话。比迁移前后输出及全部状态，记录复用成功率、恢复 TTFT、实际传输/浪费字节、活跃请求尾延迟与成功任务成本。若恢复收益不足或所有权不明确，停新迁移、排空句柄并恢复原驻留/冷重算路径。

## 精确来源与缺口

[kv_cache.py：KvCacheManager](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/memory/kv_cache.py) 支撑本地状态池/引用的基础；[P/D 文档：有边界的跨角色 KV 传输](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/pd-disaggregation.md) 说明一种专用转移，不能外推成通用分层缓存。通用后端、混合状态序列化和恢复故障协议仍是待实现能力。
