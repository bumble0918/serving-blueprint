# Expert Parallel

## MoE 路由带来的并行问题

在含有多个专家的层中，每个 token 先被 router 分配给一个或多个 expert，再由 expert 计算并把结果合并回原 token 顺序。expert parallel 把不同 expert 放在不同 rank 或执行分组中。

问题可以从 token 的生命周期推导出来：

```text
token hidden state
    → route scores
    → selected experts
    → dispatch to owner rank
    → expert computation
    → combine by token position
    → restore original order
```

因此 expert parallel 的正确性依赖于 token 身份、路由顺序、容量策略和 combine 规则。

## 路由元数据

一次 expert step 至少需要保存：

- 原 token 的 batch 和位置索引
- 被选中的 expert id
- 路由权重
- expert 所属 rank
- dispatch 后的局部位置
- combine 时的恢复位置
- 被丢弃或溢出的 token 信息

这些元数据不应通过隐含的数组排列推断。dispatch 和 combine 必须使用同一个不可变的 route plan。

```python
route = router(hidden)
plan = make_route_plan(route, expert_placement)
local_tokens = dispatch(hidden, plan)
local_outputs = run_local_experts(local_tokens)
outputs = combine(local_outputs, plan)
```

## 容量和溢出

如果某个 expert 在本步收到的 token 超过容量，系统需要提前定义：

- 增加容量并承担额外内存。
- 丢弃部分 token。
- 把 token 路由到备用 expert。
- 延迟或拆分执行。
- 让本步失败。

溢出处理会影响模型输出，属于正确性和模型行为合同，不能只作为性能开关。metrics 应记录路由负载、溢出数量和每个 expert 的服务量。

## 通信和负载均衡

dispatch 通信把 token 发送到 expert owner，combine 通信把结果送回原 token 所在的执行顺序。通信成本受以下因素影响：

- batch 中 token 数
- 每个 token 的 top-k
- expert placement
- token 在 rank 间的分布
- hidden state 大小
- 是否可以合并传输

负载均衡不能只看 expert 数量。需要观察 token 数、计算时间、通信量和尾延迟。平均负载均衡但存在一个慢 expert，仍然会拉长整个 step。

## 与 scheduler 的关系

scheduler 可以限制本步 token 数，但不应直接决定专家路由。它需要给 expert layer 留出可接受的容量和临时 buffer 预算。实际 route plan 由 runner 或模型执行层生成，再返回可观测的资源需求。

如果在执行前无法知道准确的 expert 负载，计划需要使用上界或动态失败路径。动态扩容必须有可验证的资源保留规则。

## 采样和状态

expert parallel 的输出必须回到与输入 token 相同的逻辑顺序，才能继续后续层和最终采样。不能让 rank 本地 token 顺序直接作为生成序列顺序。

每个 rank 的局部 expert 状态可以是只读权重和临时激活。请求级状态仍归属于全局请求记录和 cache manager。取消时需要停止新的 dispatch，并处理已经在通信或 expert 计算中的 token。

## 验证方法

- expert placement 改变时，路由语义和输出在允许的数值误差内一致。
- top-k 为一和大于一的路径都能恢复 token 顺序。
- expert 负载均衡、容量不足和溢出行为有独立测试。
- 空 expert、满 expert 和跨 rank 全部通信都有测试。
- combine 后的 token index 与原始 batch metadata 一致。
- 路由、dispatch、计算、combine 的时间和数据量可以分别观测。
