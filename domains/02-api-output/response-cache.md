---
id: "opt-response-cache"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-api-output", "opt-prefix-state-budget", "opt-state-affinity"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/online-serving.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md"]
tags: ["api-output", "response-cache"]
---

# 精确响应复用与失效边界

## 适用与改动

可选高级机制。before 对完全相同且允许复用的请求重复执行整条生成；after 命中已验证、身份完全一致的结果直接返回。适用于高重复、确定性或合同明确允许缓存的调用；随机采样、含时效工具结果、用户私有上下文或要求每次独立生成时不默认适用。这里不包括语义近邻命中，后者会改变任务语义。

## 支持与引入

当前材料没有证明 serving 已实现响应缓存。已有 prefix cache 只复用计算状态，不能替代完整响应缓存。先在 API 准入后、模型调度前增加可关闭 lookup，并保留 miss 原路径；若已有通用网关缓存，先核查 key/权限而非再叠一层。

key 应规范化并覆盖模型/权重/adapter、tokenizer/模板、完整消息及工具定义、采样/seed/长度/stop、输出模式与安全/业务版本；忽略任一影响输出的字段都可能错误复用。私有数据按租户/授权隔离，敏感内容按任务策略决定不缓存。值记录 token/usage、finish reason、必要 tool-call 结构及制品身份，不只存一段文本。

## 使能与调节

只在完整成功且通过质量/格式检查后原子发布；部分输出、取消、超时和错误不成为成功缓存。TTL、容量与失效规则来自时效合同；权重/策略更新通过身份失效。流式命中需按外部事件协议发送，明确命中计费和 usage 语义；不得伪装成设备生成时间。可合并相同在途工作，但每订阅者取消和慢客户端限额独立。

## 观测与退出

冷/热命中分别报告，统计实际节省的模型调用、lookup 成本、命中字节和成功任务成本。覆盖权限改变、字段只差一项、更新失效、并发 miss、断连与损坏条目，比较完整响应结构而非仅文本。若业务不允许复用、命中收益不足或身份/隔离无法证明，关闭 lookup 并旁路，不改原生成合同。

## 精确来源与缺口

[在线服务：请求、流式事件和 usage](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/online-serving.md) 支撑请求字段、SSE 与 usage 合同；[服务架构：Engine、Scheduler、Worker 与 Runner](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md) 支撑缓存可插入 API/engine 边界。缓存实现、租户策略和失效服务是待实现部分，当前无设备收益证据。
