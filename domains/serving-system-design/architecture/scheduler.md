# 请求调度

## 调度问题的本质

调度器面对的是一个不断变化的资源分配问题。

- 等待队列中有不同输入长度和输出上限的请求。
- 运行队列中的请求需要继续获得计算和状态内存。
- 每个 step 的计算预算有限。
- 内存预算决定哪些请求可以继续推进。
- 目标可能同时包括吞吐、首 token 延迟、token 间延迟和公平性。

调度器的职责是把请求状态和资源快照转换成一个有限、可验证的执行计划。它不执行模型，也不负责解释 logits。

## 资源预算

至少要分别预算以下资源：

- 本步要处理的输入和生成 token 数
- 已占用和预计增长的 KV 或 state cache
- batch 中请求和序列的数量
- sampler 和输出处理的临时空间
- 并行执行需要的通信或同步资源

生成长度还要保留两个不同的预算字段：

- `requested_output_tokens`：客户端在字段校验和 chat 格式化后声明的上限，只用于上下文边界检查。
- `effective_output_tokens`：通过上下文检查后应用服务 cap 的结果，用于 KV admission、batch 计划和请求状态推进。

调度器不得只接收裁剪后的值。正确顺序是先检查 `prompt_tokens + requested_output_tokens` 是否超过 context，再计算 `min(requested_output_tokens, server_output_cap)` 并使用结果做 admission。

一个简单的计划合同如下。

```python
@dataclass
class SchedulePlan:
    requests: list[SequenceWork]
    token_budget: int
    cache_reservations: list[Reservation]
    priority_snapshot: dict[str, float]
    batch_id: str
```

计划生成后，资源预留必须成功。预留失败时应该重新构造计划，而不是把不完整的计划交给 runner。

HTTP client concurrency、等待队列容量、活动请求上限、单个 DP 副本的实际执行 batch 和编译入口的最大 batch 行数属于不同约束。调度器提升活动请求上限时，需要同时检查模型入口、状态槽、KV admission、通信 buffer、runtime capacity 和有效行映射。客户端 concurrency 超过其中任一上限时，新增请求可能排队或被拒绝，不能据此推断设备支持对应活动 batch。

## 队列状态

可以把请求分为以下集合：

- waiting，已完成输入处理，等待首次执行。
- running，本步或此前已经获得执行资源。
- preempted，暂停并保留可恢复状态。
- stopping，已经触发结束条件，等待交付和回收。
- terminal，完成、取消或失败。

调度器每次只读取状态快照，并通过生命周期管理器提交状态变化。这样可以避免 API 线程直接改变正在执行的 batch。

## 选择策略

调度策略应从目标函数开始，而不是从某个队列算法开始。常见目标包括：

- 最大化单位时间完成的 token 数。
- 限制等待请求的首 token 延迟。
- 限制运行请求的 token 间延迟。
- 防止长请求或低优先级请求无限等待。
- 保持 cache 命中收益。
- 避免频繁抢占带来的状态复制和通信成本。

可以先为每个请求计算可解释的优先级，再进行资源约束下的选择。

```python
def score(request, now):
    age = now - request.enqueue_time
    phase_weight = 1.0 if request.phase == "decode" else 0.8
    deadline_term = deadline_pressure(request, now)
    cache_term = expected_cache_reuse(request)
    return age + phase_weight * deadline_term + cache_term


def build_plan(candidates, budget):
    ordered = sorted(candidates, key=score, reverse=True)
    plan = SchedulePlan.empty()
    for request in ordered:
        work = next_work(request)
        if plan.can_fit(work, budget):
            plan.add(work)
    return plan
```

评分只是选择顺序。最终是否可以加入 batch，还必须经过 token、cache、并行和最大 batch 限制检查。

## Prefill 与 decode 的平衡

prefill 往往带来较大的输入工作量，decode 往往需要稳定的迭代进度。把所有 prefill 放在 decode 之前会增加排队时间，把所有 decode 固定优先又可能让新请求迟迟无法建立状态。

调度器可以使用每步 token budget，把长输入拆分成有限工作量，并为 decode 保留最低进度。这个规则应明确记录在计划中，方便复现和调参。

## 抢占和恢复

当资源不足时，调度器有三种基本选择：等待、拒绝新请求、暂停已有请求。暂停的成本包括：

- 保存或转移 cache/state
- 重建执行元数据
- 丢失部分局部性
- 增加恢复延迟

如果实现支持抢占，必须规定被暂停请求的最小恢复状态。恢复后要验证 token 长度、cache 映射和采样状态一致，不能只恢复队列位置。

## 公平性

公平性不是固定的队列顺序，而是对等待和服务机会的长期约束。需要选择明确的单位，例如请求数、生成 token 数或服务时间。指标也要按相同单位统计。

需要防止以下情况：

- 长请求不断占满 token budget。
- 高频短请求让旧请求持续得不到执行。
- cache 命中请求获得无限优先，导致冷请求饿死。
- 失败重试请求绕过正常的等待时间。

## 调度器验证

- 相同输入队列和相同时间快照可以得到相同计划。
- 计划中的每个请求都有有效 cache reservation。
- 已取消请求不会进入新执行 batch。
- 资源不足时不会产生超额计划。
- 长请求、短请求、高低优先级请求都能在测试中获得定义好的服务机会。
- 调度决策和模型执行解耦，可以替换策略而不修改 runner。
