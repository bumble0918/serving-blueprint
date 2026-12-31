# 请求处理生命周期

## 请求为何需要生命周期

一次生成请求会持续多个 engine step。输入解析、tokenize、排队、prefill、decode、输出和回收不可能由一个函数隐式完成，否则取消、超时、流式交付和资源回收都会失去明确边界。

请求生命周期的核心是把“请求已经完成了什么”和“请求还持有什么资源”同时记录下来。

```text
received
  → validated
  → tokenizing
  → queued
  → admitted
  → prefilling
  → decoding
  → stopping
  → finished
```

任意可执行状态都可以进入 `cancelled` 或 `failed`。状态转换必须经过统一入口，不能由 API 线程、scheduler 和 runner 分别修改同一个状态字段。

## 输入标准化

输入标准化将外部请求转换成内部请求。步骤通常包括：

1. 检查字段类型和互斥条件。
2. 解析 prompt、消息或已提供的 token ids。
3. 使用指定 tokenizer 得到 token 序列。
4. 应用 generation config 和服务默认值。
5. 计算输入长度、最大输出长度和总长度上限。
6. 创建请求身份、采样状态和输出通道。

tokenize 结果需要记录 tokenizer 版本和特殊 token 处理方式。相同文本在不同 tokenizer 配置下可能产生不同的 cache key 和生成结果。

## 队列和接纳

进入 queued 状态表示请求已经合法，但还没有获得执行资源。接纳不应只依据请求数量，还要依据预计的 token 工作量和状态内存。

```python
def admit(request, snapshot):
    required = estimate_initial_resources(request)
    if required.exceeds(snapshot.available):
        return RejectOrWait(reason="resource_budget")
    request.state = "admitted"
    request.reservation = reserve(required)
    return Accepted(request)
```

预留和实际分配之间要有明确规则。可以先只预留最小资源，再随着生成增长，但 scheduler 必须知道下一步可能需要的资源。否则 batch 构造成功后，执行过程中才发现 cache 不足，会破坏请求状态一致性。

## Prefill

prefill 处理输入 token，并建立后续 decode 所需的 KV 或其他模型状态。prefill 可以一次处理全部输入，也可以被拆成多个 chunk。

prefill 期间要维护：

- 已处理的输入 token 范围
- 已写入的 cache 范围
- 尚未处理的输入 token 范围
- 当前请求是否已被取消
- 首 token 是否已经可以采样

对于长输入，chunked prefill 可以在多个 step 中完成。每个 chunk 完成后，状态仍然是可恢复的，不能把未完成的输入误认为完整上下文。

## Decode

decode 每次通常为每个活动请求推进一个或有限数量的生成 token。每一步都包含：

1. scheduler 选择本步请求和 token 数。
2. cache manager 提供读取和追加映射。
3. runner 使用已有状态执行前向。
4. sampler 为每个请求选择下一 token。
5. stop 逻辑判断是否结束。
6. output processor 产生增量输出。
7. 请求状态和资源映射提交。

decode 的进度不能只由生成 token 数表示。需要同时记录模型状态长度、已经交付的 token 数和未交付的解码字节。

## Stop 和交付

停止条件需要有确定的优先级。常见条件包括：

- 产生结束 token
- 达到最大新 token 数
- 命中停止序列
- 结构化输出约束达到完成状态
- 客户端取消
- 服务超时或资源策略终止

停止发生后，请求进入 stopping。该状态负责完成最后一次 detokenize、usage 统计、终止事件发送和资源释放。只有这些操作完成后才能进入 finished 或 cancelled。

结构化输出和 Tool Calling 需要在 stopping 前完成结构解析。工具起止标记跨 chunk 时，已生成 token、已发布文本和解析器缓冲区具有不同边界。解析器只有在完整调用和参数校验通过后才能发布 `tool_call`。截断或非法调用进入 failed，并沿用请求的资源回收路径。

## 取消和失败

取消请求不等价于立即删除对象。它是一个跨模块的协议。

```python
def cancel(request_id):
    request = registry.get(request_id)
    if request.is_terminal():
        return request.status

    request.cancel_requested = True
    scheduler.mark_cancelled(request)
    output_queue.close_after_flush(request)
    return "cancelling"
```

scheduler 不再把取消请求加入新 batch。runner 如果已经提交了本步执行，则由提交边界决定是否等待结果。无论结果是否返回，commit 阶段都必须检查取消标志，阻止新的输出发送，并释放资源。

## 生命周期记录

每个状态转换至少记录：

- 请求身份
- 原状态和新状态
- 事件时间
- 触发者
- 已处理输入 token 数
- 已生成和已发送 token 数
- 当前资源引用
- 失败类型和可重试性

这些记录用于恢复、指标和诊断。不要把日志文本当作唯一的状态来源。

执行超时、设备操作超时、队列超时和客户端取消需要使用不同的终止原因。超时返回给客户端后，在途设备操作仍可能持有请求状态，回收必须等到运行时完成或进入故障隔离。supervisor 重启时，需要将旧 PID 的请求计数、metrics 和设备 worker 与新实例分开记录。
