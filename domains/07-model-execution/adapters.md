---
id: "opt-adapters"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-model-execution", "opt-layer-batching", "opt-prefix-state-budget", "opt-weight-loading"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md#define-the-model-contract", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md#worker-and-executor"]
tags: ["model-execution", "adapters", "lora", "multi-model", "identity"]
---

# 多模型与多 adapter：身份、分组与驻留策略


## 是否引入及改动

少量热门 LoRA adapter 共用一个 base model 时，共享 base 权重可避免每个 adapter 复制整个模型。改动前，按 adapter 各启动一套模型或每请求卸载/加载权重；改动后，base 常驻，adapter 以版本化句柄驻留，在共享 base projection 后按行执行各自低秩增量。不同完整模型只能在能证明权重相同的部分复用，其余需要独立执行、容量和状态，不能把“多模型”理解成任意权重可合成一批。

## 实际能力检查与实现前提

当前审阅的 [Model Integration / Define the Model Contract](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md#define-the-model-contract) 说明 family/executor/runner 和 weight rules 的接入职责，没有给出通用多 LoRA batching 合同；本卡是设计假设，不能据此宣布已有开关。先确认 loader 能识别 base revision、adapter rank/scale、目标层、dtype 与 tokenizer；runner 是否有 per-row adapter ID、grouped low-rank GEMM，编译特化是否依赖 rank。缺任一项就先保持独立实例路径，不能仅在 API 加一个 adapter 名称。

改造时给 adapter 建立 immutable identity（base hash、adapter内容版本、目标模块、数值策略），装载与发布分开：加载完成、格式验证并分配 workspace 后，才让新请求取得句柄。base projection 可共享，增量按 adapter 分组执行再 scatter 回原请求行；每行必须恰好加一次，未挂 adapter 的行增量为零。prefix/KV 身份要包括 adapter 与版本，途中切换通常使旧 KV 失效；已有在途请求继续持有旧版本直到最后消费者完成，卸载不能只看请求队列已空。

## 调节、验证与退出

调节驻留预算、热门保留、grouped batch 大小和最大同时活跃 adapter 数；按 rank/目标层分组可减少 padding，也会增加小组与调度成本。量 adapter 命中/装载延迟、base共享比例、各组有效行、设备内存峰值、最冷 adapter 的尾延迟和公平性，避免热门请求饿死冷门请求。独立单请求 reference 对照混批输出，覆盖 A/B/A 请求交错、相同 adapter 名换版本、卸载时仍在途、取消/重排与无 adapter 行，检查 cross-tenant 输出和 prefix 污染。

不支持的 rank、目标模块或显存压力应在接纳前路由独立实例；不得静默忽略 adapter，也不能用低秩增量写回并污染共享 base 权重。此方案是否值得实施，由实际 adapter 负载和分组内核成本决定。

## 来源与证据范围

[Model Integration / Define the Model Contract](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md#define-the-model-contract) 只支撑模型接入与 ABI/权重职责；[Architecture / Worker and Executor](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/architecture.md#worker-and-executor) 支撑 runner 拥有常驻权重、scratch 与 cache。多 adapter 算法、身份与淘汰协议为本库待实现设计，没有源码接入或设备收益证据。
