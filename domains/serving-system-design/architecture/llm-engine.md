# Generation 推理引擎

## 引擎存在的原因

模型前向只回答“给定一组输入和状态，模型输出什么”。服务还需要回答“现在执行哪些请求、执行到哪一步、何时采样、如何结束以及如何交付”。generation engine 负责把这些问题串成重复执行的闭环。

引擎的最小抽象可以表示为：

```python
class GenerationEngine:
    def add(self, request) -> RequestHandle: ...
    def cancel(self, request_id) -> None: ...
    def step(self) -> list[OutputEvent]: ...
    def has_work(self) -> bool: ...
```

`step` 是内部进度单位，不应被外部 API 直接当作一个 token 或一个请求。一个 step 可以包含不同请求的 prefill 和 decode，也可以因为资源不足而没有执行任何请求。

## 请求状态和执行状态

引擎需要维护两类状态。

- 请求状态记录生命周期、token、采样和输出。
- 执行状态记录当前 batch、cache 映射、前向结果和提交边界。

执行状态是短生命周期的。它在计划生成时创建，在 commit 或 rollback 后销毁。请求状态是跨 step 的，不能被执行 batch 的临时数组替代。

## 引擎循环

```python
def run_once():
    events = []
    requests = registry.snapshot_nonterminal()
    plan = scheduler.schedule(requests, memory.snapshot())

    if plan.is_empty():
        return events

    try:
        prepared = runner.prepare(plan)
        model_output = runner.forward(prepared)
        token_output = sampler.sample(model_output, plan.sampling)
        updates = generation.apply_token_output(plan, token_output)
        events = output.emit(updates)
        commit(plan, updates)
    except CancelledDuringStep:
        commit_cancelled(plan)
    except Exception as exc:
        rollback(plan)
        fail_affected_requests(plan, exc)
    return events
```

在实际实现中，`forward` 可能异步提交，`sample` 可能在另一个执行队列，`output.emit` 可能受到网络背压。异步化改变的是等待方式，不能改变逻辑上的 prepare、execute、sample、commit 顺序。

## Prefill 和 decode

prefill 的主要工作是把已有输入转换成模型状态。decode 的主要工作是利用已有状态生成增量 token。两者共享模型权重和请求管理，但对以下资源的需求不同：

- 输入 token 数
- 输出 token 数
- cache 读写量
- 可合并的请求数量
- 单步延迟和公平性

引擎应在执行计划中显式标记每个请求的阶段和 token 范围，不要根据 batch 中请求的排列位置猜测阶段。

```python
@dataclass
class SequenceWork:
    request_id: str
    phase: Literal["prefill", "decode"]
    token_start: int
    token_count: int
    cache_mapping: CacheMapping
```

## 提交边界

一次执行的结果可能包含：

- 模型状态已经写入 cache
- logits 已经产生
- token 已经采样
- 输出已经发送
- 请求已经满足停止条件

这些事件不能混为一个“成功”。引擎应该定义提交边界，例如只有 runner 成功返回且 sampler 完成后，才推进生成状态。输出发送失败时，可以停止后续生成并记录交付错误，但不能重复采样相同 token。

## 进度和空闲

引擎需要区分三种没有输出的情况。

- 没有请求，系统空闲。
- 有请求但暂时没有资源，系统受限。
- 有请求且资源可用，但异步执行尚未完成，系统等待。

这三种情况对 backpressure、扩容和故障诊断的含义不同。`has_work`、`can_schedule` 和 `is_executing` 应保持独立。

## 引擎设计检查项

- `step` 可以被重复调用而不会重复推进已经提交的 token。
- 同一请求的状态更新有单一提交点。
- 失败时可以知道哪些资源已经提交、哪些仍可回滚。
- scheduler、runner、sampler 的输入输出都能用 request id 对齐。
- prefill、decode、取消和超时都可以在同一生命周期模型中表达。
- API 层不需要了解 batch 内部的排列和设备执行细节。
