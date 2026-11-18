---
id: "opt-prefix-state-budget"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-state", "opt-paged-kv", "opt-stable-state-slots", "opt-fork-prefix", "opt-state-affinity"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/memory/kv_cache.py"]
tags: ["state", "prefix-state-budget"]
---

# 引入完整 Prefix 缓存并按状态收益管理

## 改动与适用

before 相同前缀反复 prefill，或命中仅复用 KV 却遗漏递推/卷积/草稿状态；after 在可恢复的已提交边界匹配前缀，恢复完整模型状态，仅计算后缀。适用于重复系统提示/多轮复用且节省计算大于查找、复制与容量代价；低重用、状态不可恢复或身份隔离不明时保留冷路径。

## 支持与使能

[scheduler.py：SchedulerConfig 与 Scheduler](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py) 有 enable_prefix_cache、查找与确认后发布；[kv_cache.py：KvCacheManager](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/memory/kv_cache.py) 有 get_computed_blocks、acquire_group_prefix_blocks 和 grouped checkpoint。框架已支持部分路径，不能推断任意混合模型完整 snapshot。先核对目标模型 cached state 清单、缓存 key 作用域与 frontier；已启用测 token 命中和 TTFT，未启用只在全部状态能力满足后接通，无实现先补查找/引用/恢复协议。

## 实施与调节

key 必须绑定模型/权重/adapter、tokenizer/template、位置规则和精度等身份；源码 token 链式 hash 不能自动提供跨模型/租户隔离，缓存实例作用域也需审查。仅在对应计算成功确认、完整页/状态边界后发布，异步 dispatch 不能提前标 computed。全 prefix 命中仍可能保留必要 token 重算 logits，不能擅自切换不同 kernel 破坏首 token 一致性。

恢复时把 KV、递推/卷积状态、位置、rolling/草稿 checkpoint 共同推进至同一边界；边界不齐就回退较短合法命中或冷算。共享对象只读，尾部写隔离；defer/取消时回滚多取引用。按实际节省 prefill 时间/占用字节选择保留、淘汰和 snapshot 粒度，计入复制、碎片与挤出活跃 KV 的代价。

## 验证与退出

冷/热同请求对比输出、首 token 与全部可观察状态，覆盖页/状态边界、相同前缀不同后缀、跨租户、权重/模板变化、失败未发布、滚动窗口和引用复用。观测请求/token 命中、真正跳过计算、snapshot 字节/时间、容量及 TTFT/goodput。命中无收益或状态不全则关闭该类缓存，排空引用后回冷路径。

## 精确来源与缺口

固定 scheduler 的 _reconcile_async_output 和 kv_cache 的 grouped snapshot/publication 支撑确认边界。混合递推模型的完整 snapshot adapter 和缓存身份隔离需另外补证，不能用 token hash 存在代替。
