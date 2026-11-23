---
id: "opt-attention-execution"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-model-execution", "opt-paged-kv", "opt-matrix-mapping", "opt-streaming-state", "opt-hardware-pipeline"]
sources: ["https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/paged_attention_pypto.md", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md#21-attention-four-in-house-shapes-then-a-vendor-kernel", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#21-attention-make-the-gather-disappear"]
tags: ["model-execution", "attention", "paged-attention", "online-softmax", "gqa"]
---

# 高效 attention：按阶段、布局与状态选择执行


## 具体 before/after 与适用性

朴素 attention 物化整段 scores/probabilities，再做 softmax 和 PV；高效实现以 page/stack 分块，在 Cube 做 QK/PV、Vector 做 softmax，携带最大值、分母和加权和，减少大中间张量。prefill 的长矩阵与 decode 的长 KV 小 query 需要不同组织；已有 fused attention 时先查页面读取、head 复用和归一化链，不能默认替换更快。

## 核实支持并接入

建立语义表：causal/window mask、GQA/MQA、RoPE位置、softmax scale、sink、KV dtype/量化、page layout、动态 seq-lens 与输出 dtype。再沿 runner 找到真正选择的 callable，核对 block table 和 slot mapping；lib 有 kernel 不能证明 HTTP 路径已调用它。[Writing Page Attention with PyPTO / §1、§2、§4、§8](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/paged_attention_pypto.md) 的具体实现以一个 batch row、一个 KV head 及共享它的 Q heads 为任务，并区分物理 padding 与有效 head，说明按单 Q head 拆分会重复读同一 KV。

先使能正确布局的现有路径，避免先 gather 成连续缓存再 reshape；若必须转换，把转换时间与 workspace 算进对照。自研时先保留清晰的 QK→softmax→PV reference，再做 online recurrence，空块保持身份，masked logits 排除，更新最大值时同步重缩放旧分母与 numerator；sink 只进归一化、不当成普通 value 行。KV append 必须在读历史之前发布，并处理 warmup 的无效 slot，不能把负 slot 加 layer base 后再 clamp。固定版本 PA 文档 §4、§8 给出发布/同步及 ring 槽生命周期，移植时必须重新核对架构与 ABI。

## 调节与验证

分别调 query/head group、KV block/stack、worker cap、跨核 FIFO 深度和 decode split/merge；长序列可能并行 split-K，短序列额外 merge 和空 worker 会亏。量完整 attention、模型和服务；观察实际 KV 读字节、MTE、Cube/Vector 等待和 scratch，而非只看 TFLOP/s。测试页表乱序、跨页、非整块长度、空/全 mask、head padding、批变化、缓存重用；对量化路径同时检查解码格式与误差。

## 退出与来源边界

不支持的 mask、格式或 head 形状路由到兼容实现，切换保持同一缓存布局或显式转换。[Qwen §2.1 Attention](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md#21-attention-four-in-house-shapes-then-a-vendor-kernel) 记录 extern 与自研路径局部时间持平及边界融合机会；[DeepSeek §2.1 Attention](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#21-attention-make-the-gather-disappear) 支撑按真实访问消除 gather、跳全无效块的候选。两篇是来源案例，不是跨模型/跨架构收益承诺。
