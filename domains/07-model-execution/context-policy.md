---
id: "opt-context-policy"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-model-execution", "opt-prefill-budget", "opt-paged-kv", "opt-attention-execution", "opt-quantization"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/models/deepseek-v4/mtp-internals.md", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#21-attention-make-the-gather-disappear", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/paged_attention_pypto.md"]
tags: ["model-execution", "long-context", "sliding-window", "approximation", "quality"]
---

# 长上下文：精确执行与近似策略边界


## 先区分两种改动

精确执行把长 prompt 分块 prefill、历史 KV 分页并用流式 attention，保持模型原本可见的 token；近似策略截断、窗口化、挑选稀疏 KV 或压缩/量化状态，会改变信息或数值。改动前，大 prompt 一次占用执行与显存，decode 遍历全部历史；改动后，精确路径按预算增量计算且保留全历史，只有模型本来定义窗口/稀疏模式或质量合同允许时才减少可见历史。用户要求长上下文，不等于授权改模型注意力语义。

## 支持检查与使能

核对 checkpoint 的位置编码、最大位置与 RoPE 规则，runner 的 seq-lens、page table 深度、position dtype、cache-group compression/rolling 规则，不能只提高 max-model-len。[MTP Internals / Dynamic Prefill Extent、Cache Layout](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/models/deepseek-v4/mtp-internals.md) 说明内核内部 tile 与 serving chunk 不同，以及缓存组要跨 CLI、scheduler、runner 一起改；单次 prefill 的上限不是模型可承诺的上下文上限。

精确路径先让 chunk 间 position、causal mask 和 KV 写入连续，terminal chunk 才采样首 token；调节 chunk token budget 与同时 decode 的公平性，再检查缓存容量和 attention 完整读代价。若模型定义滑窗，区分绝对 position 和 ring 物理位置，保留模型要求的 sink/全局 token，跨窗口覆盖后不能让 prefix cache 命中已淘汰状态。若引入截断、摘要或检索选择，入口必须显式标明策略、版本和生效范围，重算 cache identity；这类近似路由在当前审阅材料中没有通用 runner 实现，属于待实现设计。

## 调参、验证与退出

以真实 prompt/生成长度联合分布选 chunk 与 KV 预算，不把长 prompt padding 计为有效工作。测 TTFT、decode TPOT、长短请求公平性、峰值 pages、抢占重算，以及长上下文任务质量。数值验证覆盖 chunk/page/window 边界和最大合法 position，比较分块与不分块的参考；质量集合包含远距离事实、多段干扰、跨窗口引用，不能只用局部 needle 单项替代任务质量。近似策略须报告被丢弃 token/状态及其影响，拒绝把容量扩展宣传成完全等价。

## 来源与回退

[DeepSeek §2.1 Attention](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#21-attention-make-the-gather-disappear) 支撑原模型 sliding-window/ring 直接访问与稀疏无效块处理；[Writing Page Attention with PyPTO / §1、§2、§4、§8](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/paged_attention_pypto.md) 支撑全历史 page/stack 的精确遍历。来源均不证明任意模型可任意改窗口。超位置/容量先拒绝或按用户允许策略显式处理；精确优化不稳则退旧 chunk/attention 路径，近似不达质量则关闭并重建状态。
