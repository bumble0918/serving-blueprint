---
id: "opt-structured-output"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-api-output", "opt-device-sampling", "opt-tokenization-pool"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/tool-calling.md"]
tags: ["api-output", "structured-output"]
---

# 结构化输出的约束执行与状态生命周期

## 条件与改动

可选高级机制，面向 JSON schema、grammar 或明确 tool-call 结构合同。before 无约束生成后解析/重试，或每 token 重建全词表约束；after 在采样前根据每请求 grammar 状态生成合法 token mask，缓存可共享的编译结果。只要求自由文本的请求不默认启用；单纯 tool-call 文本 parser 不等于约束解码。

## 支持情况

[scheduler.py：SchedulerConfig 与 Scheduler](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sched/scheduler.py) 已出现 constraint_spec，并在 _preempt_lowest_priority 排除 constrained 请求，因为现有重算不重放 grammar 状态；这证明部分调度接线，不能据此宣称任意 schema/采样路径支持。先核对 API schema→约束编译→matcher→Host/Device sampler 的实际链路。无实现先补 matcher 与采样能力校验；已有未启用才接入 admission；已启用需确认抢占、投机和重试不会绕过约束。

## 实施与调节

把 grammar 编译与逐步 matcher 分开：相同 tokenizer/schema/编译版本可共享只读产物，每请求持有独立可变状态。采样前合并 grammar、EOS/min_tokens 和其他 logits 处理；采样结果被确认后才推进状态。异步/投机的未提交 token 必须可回滚，无法支持则在准入时拒绝组合或选 reference。

先测 grammar 编译、逐步 mask、词表扫描和 Host/Device 传输，缓存稳定转移或允许集合；有限控制编译缓存、mask 表示与执行位置。不能仅为了设备采样删除约束或让非法 token 经后处理消失。

## 验证与退出

用独立 schema/parser 检查完整输出与流式前缀，覆盖 Unicode、token 跨 grammar 边界、无合法 token、EOS、长度截断、取消、重算和并发隔离。记录有效结构率、任务成功率、重试成本、ITL 和缓存内存。状态不同步、语义被简化或组合能力未知时回退已验证采样路径/拒绝不支持请求。

## 精确来源与缺口

上述固定 scheduler 符号支撑重算限制；[Tool Calling：格式化与解析合同](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/tool-calling.md) 说明工具调用服务接口。材料未完整审阅 grammar 引擎，具体 schema 覆盖和 mask 后端仍需补证，不虚构配置项。
