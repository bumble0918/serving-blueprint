# Tensor Parallel

## 为什么切分张量

当单个执行副本无法在可接受的资源预算内保存或计算完整模型时，可以把权重和中间张量沿某个维度分片，让多个 rank 协同完成一次前向。

tensor parallel 的核心不是“把矩阵切开”本身，而是保证分片计算与完整计算在语义上等价，同时把必要的局部结果组合起来。

## 分片契约

每个被切分的算子需要定义：

- 输入张量的全局形状和局部形状
- 权重的分片维度
- 局部计算结果的语义
- 需要的 collective 操作
- 输出属于局部还是全局表示
- rank 间的顺序和错误处理

例如，一个线性变换可以按输出维切分。每个 rank 得到部分输出，后续算子可能直接消费分片结果，也可能需要拼接。按输入维切分时，各 rank 产生部分累加结果，通常需要规约。

```python
local_weight = shard(weight, rank, world_size)
local_output = matmul(input, local_weight)
output = combine(local_output, mode=operator_contract.combine_mode)
```

## 通信是计算的一部分

通信不能被视为实现细节，因为它改变了执行时间、内存占用和失败边界。设计时需要写清：

- 通信发生在哪个模型阶段。
- 通信输入是否仍被后续计算使用。
- 规约或收集的结果何时可见。
- 通信是否可以与下一段计算重叠。
- 一个 rank 失败时整个请求如何终止。

如果一个算子在不同分片方式下需要不同通信，应把通信类型作为算子合同的一部分，而不是由调用方根据张量形状猜测。

## 请求 batch 和 rank 对齐

所有 rank 必须看到一致的逻辑 batch 结构。即使每个 rank 持有不同的权重分片，以下信息也必须一致：

- request id 顺序
- token 位置
- prefill 或 decode 阶段
- cache 逻辑长度
- sampling 结果的对应关系

可以让每个 rank 保存局部 metadata，但其索引语义必须由同一份执行计划派生。

## 并行生成步骤

```text
scheduler 生成全局计划
    ↓ 广播或派生 batch metadata
各 rank 准备局部输入和权重视图
    ↓
各 rank 执行局部前向
    ↓ collective 组合必要的激活
    ↓
产生全局语义的 logits 或采样输入
```

采样可以在一个 rank 完成后广播 token，也可以使用分布式采样。无论方式如何，token 选择结果必须有单一来源，避免多个 rank 各自推进请求状态。

## 与 KV cache 的关系

KV cache 是否按 rank 分片取决于 attention 和状态布局。cache manager 需要知道：

- 每个 rank 保存哪些头或状态分量。
- 逻辑页如何映射到每个 rank 的物理页。
- 释放时各 rank 是否必须同步。
- prefix sharing 是否允许跨 rank 复用。

不能仅复制同一份 page table 就假设 cache 在所有 rank 上可用。page table 的语义和物理位置属于并行布局合同。

## 失败和恢复

集体通信通常要求参与 rank 一致进入同一操作。一个 rank 在通信前取消请求时，不能只在本地删除请求。需要由并行组协议决定取消、跳过、终止或重建。

验证时要覆盖：

- world size 为一时的退化路径。
- 不同 batch 长度和不同序列长度。
- 需要规约和需要拼接的算子。
- 通信与计算重叠时的 buffer 生命周期。
- 单 rank 错误后的请求和服务状态。
