# Continuous Batching

## 为什么需要动态 batch

生成请求的输入长度、输出长度和到达时间都不同。静态 batch 要等一组请求同时准备好，并在最慢请求结束前保留 batch 槽位，导致计算和内存利用率下降。

continuous batching 把 batch 定义为每个 engine step 的临时执行集合。请求可以在 step 之间加入、暂停、完成或移除。

```text
step 0: A prefill, B prefill
step 1: A decode, B decode, C prefill
step 2: A decode, C decode, D prefill
step 3: C decode, D decode
```

它的关键收益来自迭代级调度，而不是某种特定的 batch tensor 格式。

## 进度单位

系统需要确定每个请求在一个 step 中推进多少 token。最简单的 decode 模式是每个请求一个 token。prefill 可以处理多个 token，也可以使用 chunk。

scheduler 每次构造一个工作集合，并给出本步的 token 范围。batch 的生命周期只覆盖 prepare、execute 和 commit。

```python
def make_iteration(active, waiting, budget):
    plan = scheduler.plan(active, waiting, token_budget=budget)
    runner_input = runner.prepare(plan)
    output = runner.execute(runner_input)
    updates = generation.advance(output, plan)
    return commit(updates)
```

## 加入和移除

请求只能在定义好的边界加入 batch。常见边界是一个 step 开始前。请求在 step 中完成后，可以在 commit 阶段移除，并释放其执行槽位和可回收资源。

移除条件包括：

- 结束 token
- 达到最大长度
- stop sequence
- 客户端取消
- 执行失败

移除时不能只从 batch 数组删除。还要更新请求 registry、cache 引用、输出队列、指标和路由状态。

## Batch metadata

动态 batch 需要把不规则请求压缩成统一执行输入。metadata 通常包括：

- request id 列表
- 每个请求的阶段
- 每个请求的 query token 数
- sequence length
- token 和 cache 的 offset
- 本步输出对应的 sampling index

所有 rank 和后续输出处理都要使用同一份逻辑映射。

## 吞吐和延迟

continuous batching 的目标不是让 batch 尽可能大。batch 变大可能提高吞吐，也可能增加：

- 单步等待时间
- prefill 对 decode 的干扰
- cache 压力
- 输出队列和 host 内存
- 通信和 metadata 开销

调度器需要用 token budget、cache budget 和服务目标共同限制 batch。性能评估应同时报告 throughput、TTFT、ITL、尾延迟和资源使用。

## 背压

当客户端消费慢时，服务不能无限积累已生成但未发送的输出。可选策略包括：

- 限制单请求输出缓冲。
- 暂停该请求的后续采样。
- 限制全局未交付 token 数。
- 超出阈值后取消请求。

暂停输出不应使 cache 和 sampler 状态变得不可恢复。恢复时要保证不会重复发送已确认的增量。

## 验证方法

- 请求在不同 step 加入和退出时不会影响其他请求的 token 对齐。
- prefill 和 decode 混合时，每个请求仍使用正确的位置和 cache。
- 一个请求结束后，下一个请求可以复用释放出的调度和内存资源。
- batch 排列改变不会改变请求级结果。
- 高到达率、长短请求混合和慢客户端场景有独立测试。
