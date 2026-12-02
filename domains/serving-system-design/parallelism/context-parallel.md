# Context Parallel

## 为什么切分上下文

长上下文请求的计算和状态可能超过单个执行分组的预算。context parallel 把序列位置或上下文状态分布到多个 rank，让每个 rank 处理部分上下文，再通过通信得到完整 attention 所需的信息。

它切分的是序列维度或上下文状态。它与 tensor parallel 的切分维度不同，也与 data parallel 的请求分区不同。

```text
one request context
[positions 0 ... a] [positions a ... b] [positions b ... n]
       rank 0              rank 1              rank 2
```

## 正确性要求

因果 attention 的每个 query 位置只能访问允许的历史位置。上下文切分后，rank 需要知道：

- 本地保存的逻辑位置范围。
- 当前 query 属于哪个位置范围。
- 远端 key/value 的可见范围。
- 远端结果如何参与本地 softmax 或输出合并。
- page table 和状态长度如何映射到各 rank。

不能把跨 rank 的局部 attention 结果简单相加，除非该 attention 算法的归一化和合并合同允许这样做。

## 分块 attention 的抽象

对一个 query，完整 attention 可以看成对多个上下文分区计算局部统计，再合并局部统计。

```python
local_state = attention_partial(query, local_keys, local_values)
remote_state = exchange_partial_state(local_state)
full_state = merge_attention_partials(remote_state)
```

对于需要在线 softmax 的实现，局部结果通常不能直接平均。需要传递足够的归一化统计量，例如局部最大值、归一化和加权输出。具体表示属于执行后端合同，系统设计需要保留这个语义要求。

## Prefill 和 decode

prefill 的 query 数量大，context parallel 可以把长输入划分为多个范围并并行处理。decode 每次只有很少的新 query，但仍可能需要访问完整历史上下文，因此远端状态通信可能成为主要成本。

调度器需要把 context parallel 的组身份、请求位置范围和 cache 分片传给 runner。请求在多个 rank 上有一致的生命周期，但每个 rank 只拥有局部状态。

## KV cache 分片

cache manager 需要描述全局逻辑位置到 rank 和物理页的映射。

```text
logical position
    → context rank
    → local page table
    → physical cache block
```

释放、前缀共享、迁移和恢复都必须处理多 rank 引用。某个 rank 释放本地页不能代表整个请求已经释放。

## 通信和调度

context parallel 通信通常有两类：

- 交换远端 K/V 或中间 attention 状态。
- 同步请求的完成、取消和资源状态。

通信可以和本地计算重叠，但 buffer 必须持续到通信完成。scheduler 应将通信预算和最慢 rank 的执行时间纳入 step 估计，否则本地快 rank 的吞吐不能代表端到端吞吐。

## 取消和失败

一个请求在 context group 中具有共同的生命周期。任一 rank 检测到取消、cache 错误或执行失败，都需要把终止信息传播给其他 rank。不能让某些 rank 继续等待永远不会到达的通信。

恢复时需要检查：

- 全局已提交位置长度
- 每个 rank 的本地 cache 范围
- 未完成的通信操作
- 请求是否已经向客户端发送输出

## 验证方法

- context parallel 为一时退化为普通路径。
- 不同上下文长度和跨分区边界的 query 输出一致。
- 本地 attention、远端通信和合并顺序有可观测记录。
- decode 访问完整上下文时，远端状态不丢失。
- 多 rank 取消、失败和资源释放不会死锁。
- cache 分片释放、前缀共享和恢复都有独立测试。
