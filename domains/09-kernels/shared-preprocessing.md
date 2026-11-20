---
id: "opt-shared-preprocessing"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels", "opt-cube-tile-budget", "opt-physical-layout"]
sources: ["https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md#13-stream-a-weight-once-not-once-per-token-block", "references/artifacts.md#perf-methods"]
tags: ["kernels", "m01", "reuse", "preprocessing", "activation-quantization"]
---

# 共享重复预处理

来源方法编号：M01；原始方法资料的获取和版本登记待后续补充。不同来源的同源重述不构成两份独立性能证据。


## 具体改动与适用算子

改动前，稀疏 attention 的每个 head 重新 gather/decode 同一 KV，或 projection 每个 N tile 重新量化同一 M/K 激活；改动后，按实际共享的请求、head group 或独立投影 group 处理一次，结果留片上或物化有界 scratch 给消费者。相同 shape 不代表相同数据：不同请求、专家、adapter 与更新 epoch 不能共享。适用 gather/dequant、activation quant、grouped projection 和共享归约输入。

## 修改步骤与有限试验

先标出原循环中 gather/quant 的位置，逐项列它依赖的轴；只有值和 scales 不依赖 N，才能移出 N loop。统计重复次数、原始/解码字节以及共享结果的读次数，比较三类候选：扩大 N 减重复、group 内预量化到 scratch、保留原即时计算。全缓存解码再跨 query 复用还要计未选择行的解码，不能用“所选行少”直接证明全解码划算；只有缓存有界、选择重叠时才加入这一候选。

投影试验先固定 M/K、数值格式和消费者 tile，一次只改变预处理位置；下一轮再联合 N 宽度、量化 worker 粒度。grouped MX 的 scale-plane 必须按 group 独立 packing，不能把所有 group 的原始 backing 全局 reshape。为 scratch 明确 producer 完成、所有消费者结束、下次覆盖三段依赖；共享活跃区不能只按最后一次提交时刻释放。

## 观测、失败与退出

除完整算子时间外，记录量化/gather 调用或逻辑块数、Vector/Cube busy、scratch 峰值、权重与结果重读。高 Vector busy 只支持去查重复处理，不能定位到某个除法，更不能把替换除法的中性结果等同共享失败。多一个 GM 写回、丢失片上局部性或大范围解码可能使候选更慢；保留 selected-only/即时路径作低复用回退。

正确性用同 shape 不同内容/不同 epoch、重复调用、poison 未用槽、group marker 和非整块尾行检查；消费者必须看到自己请求的 scales、索引和数据。复用赢后重新量瓶颈，不把与 tiling、epilogue 联合改变的收益全归因此项。

## 来源与证据范围

原方法 M01 的 MLA 共享 KV、C2A 跨 N 量化与 group-local packed-scale 小节支撑上述试验设计；初始 M01–M04 参与联合优化，没有独立因果增益。[Qwen §1.3 Stream a weight once](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md#13-stream-a-weight-once-not-once-per-token-block) 补充跨 token block 权重复用这一相邻机制。目标算子是否有真实共享域与完整收益仍为假设。
