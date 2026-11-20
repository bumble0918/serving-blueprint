---
id: "opt-streaming-state"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels", "opt-reduction-decomposition", "opt-buffer-lifetime", "opt-attention-execution"]
sources: ["https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/paged_attention_pypto.md", "references/artifacts.md#perf-methods"]
tags: ["kernels", "m03", "online-softmax", "scratch", "streaming-reduction"]
---

# 流式归约与有界 Scratch

来源方法编号：M03；原始方法资料的获取和版本登记待后续补充。不同来源的同源重述不构成两份独立性能证据。


## 具体改动与适用性

改动前，attention 先写完整 scores/probabilities，或分块阶段每次分配大临时张量；改动后，仅保存足以继续计算的状态与有限 tile buffer。适用于 online softmax、可合并统计/加权和与长中间流；若下游必须逐元素访问完整中间值，没有相应充分统计量就不能删存储。

## 代数与修改步骤

softmax 维护 `m`（历史最大值）、`l`（移位后指数和）、`a`（对应 weighted numerator）。新 tile 最大值为 `mt` 时，令 `m'=max(m,mt)`，旧 `l/a` 先乘 `exp(m-m')`，再加入 `exp(score-m')` 的新贡献；最后输出 `a/l`。先推导空输入/全 mask 的身份与零分母规则，避免 `-inf-(-inf)` 产生 NaN。sink/logit-only 项只更新归一化，不是有 value 的普通 KV 行。

从保留完整中间值的 reference 起，改为逐 chunk 处理并携带状态，优先维持原归约顺序；只有数值合同允许再并行 split/merge。按实际 dtype、physical pitch、同时活跃 buffers 与 pipeline depth 算 scratch，不按逻辑 payload 估容量。可复用 GM ring 每个槽要有写→读 RAW、读完→覆盖 WAR 和写序 WAW；下次 producer 开始前必须等该槽所有消费者，而非只等它的第一个读取任务。

## 有限试验与验证

固定 worker 数，选小、中、能覆盖单完整窗口的 chunk，比较省掉的 GM 字节、增加的循环/launch、状态 rescale 次数与峰值 scratch，再单独试 pipeline 深度。较大 chunk 可减少 merge，却扩大 scores/softmax UB；短 window 能单 tile 时应与直接一次 softmax 对照，不能保留不需要的 online 状态当默认。

用极大/极小 logits、后块出现最大值、空块/全 mask、只含 sink、非整块尾和跨调用 scratch 重用验证；poison ring 槽和非活跃区可揭露过早覆盖。报告完整算子/模型时间及内存，而非只报告 allocation 次数；两遍算法或反复读输入可能吃掉节省。若无有效统计量、数值不达标或 state 控制成本高，就退回物化或更简单单块路径。

## 来源与证据范围

原方法 M03 明确 online 状态、sink 和 RAW/WAR/WAW；它参与初始 MLA 联合重构，不能拆出单项收益。[Page Attention §2.2、§6、§8–9](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/paged_attention_pypto.md) 给出 score/P/PV ring 的实际 writer/reader 与 online 更新组织；该模型的槽数、核心数属于实例，不是全局常数。目标 shape 的 chunk 和收益仍需验证。
