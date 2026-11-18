---
id: "opt-speculative-length"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-model-execution", "opt-device-sampling", "opt-paged-kv", "opt-stable-state-slots"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/models/deepseek-v4/mtp.md#8-device-dpep-serving", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/models/deepseek-v4/mtp-internals.md#mtp-state", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sampling/capabilities.py", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#43-collapse-l2-submissions"]
tags: ["model-execution", "speculative-decoding", "mtp", "acceptance", "rollback"]
---

# 投机解码：引入、使能与长度策略


## 引入价值与 before/after

普通自回归每次 target forward 提交一个 token；投机路径先产生一段 draft，再让 target 成批验证，只提交已接受前缀与算法规定的修正 token。价值来自每次 target 调用覆盖更多最终 token，代价是 draft 计算、验证额外行、状态回滚和容量预留。低负载长 decode 且 draft 接受率足够时值得试；target 已被高并发填满、draft 很贵或输出短时可能亏损，不能只看接受率。

## 先查实际能力，再使能

分清独立小模型 draft、共享模型 MTP、检索 draft；它们的权重、分布保证、KV 和调度需求不同。[MTP / 8-Device DP/EP Serving](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/models/deepseek-v4/mtp.md#8-device-dpep-serving) 明确支持特定 DeepSeek V4 MTP 配置：`--speculative-config` 的 `method="mtp"`、`num_speculative_tokens`；此处是固定版本文档事实，不是其他模型的通用开关。先核对 executor、编译变体、checkpoint、拓扑和采样支持，不能把 lib 中存在 MTP kernel 等同当前 runner 已接入。若无路径，需补 draft 生成、target 验证和正确的接受/拒绝算法；greedy 的 token 相等验证不能直接当作随机采样的分布保持协议。

## 修改与状态处理

把主路径从 target→Host sample→下一步，改成 draft→target verify→提交/修正→下一轮。为所有可能访问的 speculative positions 预留 pages；只推进已提交 token 数，拒绝位置的 KV、隐藏状态与计数必须按模型协议回滚或作废。terminal prefill 先得到首个采样 token 再初始化 draft；异步路径用稳定 request ID、slot、generation，防止排队中的旧 step 写入复用槽。完成、取消、preempt 和跨页都应释放未提交预留。[MTP Internals / MTP State](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/models/deepseek-v4/mtp-internals.md#mtp-state) 记录这一版本的 prepare/dispatch/reclaim 和 slot-generation 方案，可作为审阅目标，不强制其他实现照搬。

## 调节、验证与退出

以 K=0 的普通路径为对照，只选少量候选 K，记录每次 target 验证行数、接受前缀长度分布、每个最终 token 的 draft/target 时间、总 KV 预留、并发容量及 SLO goodput。K 变大可能触发更小的 batch tile，而非单纯线性多做 draft；固定版本 MTP 文档明确 K 对应不同 decode tile，并对 K>1 自动禁用 prefix cache，必须把两种成本一起比较。

验证全接受、首位拒绝、中间拒绝、EOS/stop/max-token 边界、跨页、请求重排及槽复用；随机路径另证目标分布，不能只检查生成文本能读。[sampling_capabilities()](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/sampling/capabilities.py) 的 MTP min-token 限制应在接纳时处理。在线 K 策略以负载、剩余长度和接受历史为依据，使用稳定观测窗口避免振荡；收益不稳、能力不满足或状态异常时停用投机并从最后已提交状态继续，不能把 draft 当最终输出。

## 来源与证据范围

[MTP / 8-Device DP/EP Serving](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/models/deepseek-v4/mtp.md#8-device-dpep-serving) 支撑固定执行器的配置、tile 与 prefix 限制；[MTP Internals / MTP State](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/models/deepseek-v4/mtp-internals.md#mtp-state) 支撑预留与提交状态；[Decode Optimization §4.3 Collapse L2 submissions](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#43-collapse-l2-submissions) 记录三次提交合并后的一次提交未必提高稳态性能。通用价值判断与动态 K 为设计假设，本卡没有设备收益结论。
