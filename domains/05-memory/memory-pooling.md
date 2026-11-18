---
id: "opt-memory-pooling"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-memory", "opt-buffer-lifetime", "opt-paged-kv", "opt-cost-admission"]
sources: ["https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/passes/37-memory_reuse.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md"]
tags: ["memory", "memory-pooling"]
---

# 设备内存池、Workspace 与峰值规划

## 改动与适用

before 高频分配/释放和重复 scratch 推高 Host 成本、碎片及 OOM；after 按可证明不重叠的寿命预分配/复用内存，限制池容量。适用于分配位于热路径、峰值临时区大或高水位碎片；常驻权重/KV 本已池化时不再重复套池，泄漏先修生命周期。

## 支持状态与分层

serving 架构已有 runner 常驻权重、scratch 和设备 KV 池；PyPTO 有编译期 MemoryReuse，但这与服务级设备 allocator 池不同。已有服务池先测容量/碎片；未接池则把分配移到初始化/有限 shape 变体准备；无 allocator 接口时先设计租约，不能把任意指针别名交给 kernel。

## 实施与调节

列每 rank 常驻池、请求 state、step 临时区、在途上传、输出、通信域与编译缓存，按真实重叠峰值规划而非单图最大值相加/取最小值。池按设备、对齐、dtype/layout/容量约束和用途分组；实际安全可复用时间由最后读者/完成 fence 决定。容量不足走有界等待/准入或已验证直接分配 fallback，不无限扩池。

kernel 内存复用需看 compiler planner：[MemoryReuse：planner 边界与禁用别名条件](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/passes/37-memory_reuse.md) 说明按 lifetime 共享 MemRef，部分 planner 跳过此 pass；cast、workspace、异步逃逸等限制不能靠 Host 推断。先检查实际 IR/live allocation，再缩 scratch 或改图边界，不能手工覆盖仍活跃中间值。

## 验证与退出

分别测 reserved/used/峰值、空闲块分布、分配次数/延迟及等待。用交错 shape、长短请求、延迟完成、并发输出读者、取消和重复部署检查毒化区、跨请求数据和关服释放。固定总 HBM 比 goodput，防止预留池挤出 KV 后吞吐下降。任何早复用/别名错误就停止池复用并排空；无净收益则缩池或保留原 allocator。

## 精确来源与缺口

[服务架构：Engine、Scheduler、Worker 与 Runner](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md) 支撑 runner/KV 池职责；固定 MemoryReuse 文档支撑编译期复用，不证明 runtime 池接口已存在。设备 allocator 的失败/隔离协议和具体池统计需按目标 backend 补充。
