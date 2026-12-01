# 模型前向执行

## Runner 的问题边界

ModelRunner 把调度器生成的逻辑工作转换为模型可以执行的输入。它负责模型权重、输入张量、位置和状态 cache 之间的组合，并返回采样所需的输出。

Runner 不决定请求优先级，也不决定何时结束请求。它只执行已经冻结的计划。

```text
SchedulePlan
  → batch metadata
  → input tensors
  → model forward
  → logits or equivalent sampling input
```

## 执行计划合同

runner 的输入需要显式描述不规则 batch。不能只传一个 padded tensor，再让模型猜测每个请求的边界。

```python
@dataclass
class BatchMetadata:
    request_ids: list[str]
    phase: list[str]
    token_counts: list[int]
    position_ranges: list[Range]
    sequence_lengths: list[int]
    cache_mappings: list[CacheMapping]
    sampling_indices: list[int]
```

如果采用 packed 输入，需要同时提供每个请求的起始偏移和长度。如果采用 padded 输入，需要提供有效 mask 和真实长度。两种表示的共同要求是每个输出位置都能回到唯一的 request id。

## 权重和执行上下文

模型权重在服务启动阶段加载，并在 runner 生命周期内保持只读。执行上下文可以包含：

- 权重句柄
- 模型配置
- cache manager 的视图
- 临时激活空间
- 并行组上下文
- 编译或执行计划缓存

执行上下文不应保存某个请求的隐式状态。请求状态必须通过 batch metadata 和显式 cache mapping 传入。

## Prefill 和 decode 输入

prefill 通常需要处理多个连续输入 token，并为这些位置写入状态。decode 通常为多个请求各处理一个或有限数量的新增 token，并读取各自的历史状态。

runner 应在输入合同中区分：

- 本步计算的 query token
- 可被 attention 或其他状态访问的历史 token
- 本步需要追加的状态位置
- 输出 logits 对应的 token 位置

```python
def prepare(plan):
    metadata = make_metadata(plan)
    model_input = pack_tokens(plan)
    position = make_positions(plan)
    cache_view = cache_manager.view(plan.cache_reservations)
    return ExecutionInput(model_input, position, metadata, cache_view)
```

## 状态写入

模型前向和 cache 写入的先后必须由 runner 合同定义。常见方式是模型在生成 K/V 后直接追加状态，再用状态执行 attention，也可以由引擎在层间调用独立的 cache 写入操作。

无论采用哪种方式，都需要确保：

- 写入位置和逻辑 token 位置一致。
- 一个位置不会被两个请求覆盖。
- 失败时可以识别已经写入的范围。
- 请求取消后，部分写入不会被错误地复用于另一个请求。

## 输出合同

runner 可以返回完整 logits、候选 logits 或后端特定的采样输入，但必须说明：

- 输出对应哪些 request id。
- 输出对应序列中的哪个位置。
- 是否已经应用温度、mask 或其他变换。
- 是否包含需要在 host 侧处理的元数据。
- 输出的生命周期到何时结束。

如果采样在设备上完成，也要返回每个请求的 token、logprob 所需数据和完成状态，避免 output processor 依赖不可见的设备内部顺序。

## 异步执行

异步 runner 可以把准备、提交和收集拆开。

```python
handle = runner.submit(execution_input)
# scheduler 可以准备下一批，但不能修改 handle 引用的输入或 cache
result = runner.collect(handle)
```

提交后，输入张量、metadata 和 cache reservation 的生命周期必须至少持续到执行完成。要回收临时空间，应以完成事件为准，不能以 submit 返回为准。

## Runner 验证

- 单请求和混合 batch 的输出都能通过 request id 对齐。
- 输入长度、位置和 cache mapping 的边界条件有测试。
- prefill 和 decode 的状态写入可以被独立检查。
- runner 失败时不会悄悄推进请求 token 计数。
- 异步执行不会在设备仍读取时释放输入或 cache。
- 同一计划重复执行的副作用边界明确。
