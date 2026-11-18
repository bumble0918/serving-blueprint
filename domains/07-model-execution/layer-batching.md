---
id: "opt-layer-batching"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-model-execution", "opt-continuous-batching", "opt-shape-buckets"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md#define-the-model-contract", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md#13-stream-a-weight-once-not-once-per-token-block", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/cube-tile-tuning.md#tune-the-row-tile-first"]
tags: ["model-execution", "layer-batching", "effective-rows", "weight-reuse"]
---

# 按层共享权重并处理有效 batch


## 从逐请求执行改成按层执行

改动前，对每个请求走完全部层，投影重复读权重并形成许多小 GEMM；改动后，同一层把可兼容的有效 token 行合成矩阵，共享权重读取，再按请求各自的 position、KV 映射与 mask 继续下一层。它解决模型内部的执行组织，连续批处理负责哪些请求进入当前 step；已有按层 batch 的 runner 应直接检查有效行和 tile，不重写调度器。

## 支持检查与修改步骤

沿 [Model Integration / Define the Model Contract](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md#define-the-model-contract) 核实 PrefillBatch/DecodeBatch 到 kernel 参数的 lowering。先列出能共享的 checkpoint、量化格式、并行放置、adapter 和执行阶段，不能把同名模型、不同权重版本的行混算。建立稳定 request-ID→本步 row 的映射；把逐请求 projection 循环换成按层的 active-row GEMM，attention 仍用每请求长度、block table 和 slot mapping，随后按相同映射分发 logits。prefill 有多行、decode 通常单行，投机验证含多行，应保留 token-position 与请求边界，不能只传 batch 大小。

先用当前 bucket 的 physical capacity 和 active extent，屏蔽 padding 行的缓存写入、采样与状态更新；只有数学身份值不足以保护副作用。再分别调整 GEMM 的行 tile、独立输出轴和 Vector epilogue，观察重复权重流量与尾块；扩大 M 可能降低权重重读，也可能扩大 Acc、Mat 和后处理 live range。若 runner 原本固定按 capacity 工作，优先修有效区，避免把无效行合批成看似很高的 tokens/s。

## 验证与退出

同一请求分别单独执行和与长短请求混批，比较各层参考输出、最终 token、KV 位置和结束处理；插入请求、移除中间行、提前结束、相同 prompt 不同 adapter、投机部分接受都应保持身份。量用户有效 token 吞吐、TPOT、排队时间、active/capacity 比和每层权重流量；等待凑批的额外排队不属于免费收益。小 batch 或异构参数无法共享时路由原独立执行，保留准确的行拆分与状态提交。

## 精确来源与缺口

[Model Integration / Define the Model Contract](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md#define-the-model-contract) 支撑 scheduler-owned pages 到 runner/kernel 的职责边界。[Qwen §1.3 Stream a weight once, not once per token block](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md#13-stream-a-weight-once-not-once-per-token-block) 支撑跨 token block 权重复用；[Cube Tile Tuning / Tune the row tile first](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/cube-tile-tuning.md#tune-the-row-tile-first) 支撑生产行分布与资源制约。来源不证明任意 runner 支持跨请求按层重排；该接入与收益仍需目标验证。
