# API 和可观察性

## API 的第一性原理

API 是客户端对生成状态的观察和控制接口。服务内部可以使用不同的 scheduler、cache 和并行方案，但客户端必须能够知道请求是否被接受、结果是否持续产生、请求何时结束以及失败发生在哪里。

一个生成 API 至少要表达以下信息。

- 输入内容和输入顺序
- 生成约束，例如最大新 token 数、停止条件和采样参数
- 请求身份和可选的幂等身份
- 是否使用流式响应
- 是否需要 token 使用量、logprobs 或其他附加结果
- 取消和超时语义

兼容常见的 OpenAI 风格协议时，应把协议兼容限制在边界层。内部请求对象需要采用稳定、与 HTTP 字段无关的表示。

```python
class Request:
    id: str
    input_tokens: list[int]
    sampling: SamplingConfig
    max_new_tokens: int
    stream: bool
    deadline: float | None
    client_metadata: dict
```

一个非流式请求可以采用下面的协议形状。字段名称可以因兼容目标而变化，但它们表达的语义需要映射到同一份内部请求对象。

```json
{
  "model": "model-id",
  "messages": [
    {"role": "user", "content": "input"}
  ],
  "stream": false,
  "max_tokens": 128,
  "temperature": 0.7,
  "top_p": 0.9,
  "stop": ["<stop>"]
}
```

## 输出预算和上下文边界

服务需要区分请求声明的输出预算和服务实际采用的输出预算：

```text
requested_output = max_completion_tokens 或 max_tokens
effective_output = min(requested_output, server_output_cap)
```

tokenize 和 chat template 完成后，必须先用 `input_tokens + requested_output` 检查模型上下文上限；超出上下文的请求不能因为服务 cap 较小而被静默接受。通过检查后，再将预算裁剪为 `effective_output`，并用裁剪后的值做 KV admission、调度和内部请求状态。

`max_completion_tokens` 与兼容的 `max_tokens` 应映射到同一内部字段，并在服务兼容合同中明确两者同时出现时的优先级或拒绝策略。该策略必须通过行为用例验证，不能由通用 API 层隐式决定。schema 层负责类型和正数校验；上下文检查必须基于格式化后的真实 token 数。工具调用、Thinking 和流式解析不能绕过这条预算链路。

响应需要包含请求身份、选择结果、终止原因和可选 usage。模型名称属于服务路由信息，不能替代服务内部的模型版本身份。

```json
{
  "id": "request-id",
  "object": "chat.completion",
  "choices": [
    {
      "index": 0,
      "message": {"role": "assistant", "content": "output"},
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 3,
    "completion_tokens": 5,
    "total_tokens": 8
  }
}
```

流式接口可以使用 SSE。每个 data event 只携带自上一个事件之后确认的增量，终止时发送带有 `finish_reason` 的事件，再发送协议约定的结束标记。服务必须在客户端断开后停止继续积累输出，并进入取消处理。

## Tool Calling 和协议兼容

Chat 服务如果支持工具调用，需要把工具定义、工具选择、assistant 工具调用历史和 `role=tool` 结果映射到同一份内部请求。普通响应使用 `message.tool_calls`，流式响应使用 `delta.tool_calls`。完整工具调用使用稳定的调用 ID、JSON 字符串参数和明确的 `finish_reason`。

工具调用的特殊 token、chat template、参数 Schema 和流式解析属于模型能力的一部分。服务在能力清单中声明支持的 `tool_choice`、并行调用、Thinking 组合和工具结果续接，客户端兼容层不应隐藏未实现的执行能力。[Tool Calling 和 Agent 请求](tool-calling.md)

OpenAI 兼容层应把未知扩展字段、明确不支持的字段值和 JSON 结构错误分层处理。客户端默认采样参数可以在边界层被接受，内部执行语义需要通过响应、文档和测试明确。Azure deployment 和 Anthropic Messages 等协议适配应复用内部请求对象，并分别验证认证头、模型标识、usage、终止原因和 SSE 事件。

## 请求接口

典型生成接口包含以下语义。

- `POST /v1/completions` 接收单段输入并生成后续 token。
- `POST /v1/chat/completions` 先将消息序列化为模型输入，再进入同一生成引擎。
- `GET /v1/models` 返回服务当前可用的模型身份和版本。
- `GET /health` 表示进程是否存活。
- `GET /ready` 表示模型、权重、tokenizer 和执行 worker 是否已准备好。
- `GET /metrics` 返回当前可观测指标。

健康和就绪需要区分。进程存活不能说明新请求可以被安全接纳。正在加载权重或等待执行 worker 时，服务可以存活但尚未就绪。

## 流式响应

流式响应的核心是单调交付。每个事件只追加内容，客户端不需要重新解释此前已经确认的 token。

```text
request accepted
  → response headers
  → token delta 1
  → token delta 2
  → ...
  → usage event, optional
  → terminal event
```

输出处理器需要保存两个边界。

- 已经由 sampler 确认的 token 边界
- 已经编码并发送给客户端的文本边界

二者不能简单等同。一个 token 可能与后续 token 共同决定 UTF-8 字符、特殊 token 或结构化输出状态。服务可以延迟发送尚未安全解码的字节，但必须保证请求完成时所有可交付内容都已处理。

伪代码可以表达这一关系。

```python
def emit_sample(request, token):
    request.generated_tokens.append(token)
    text, safe_end = detokenizer.decode_safe_prefix(
        request.generated_tokens,
        request.sent_text_offset,
    )
    if safe_end > request.sent_text_offset:
        send_delta(request.id, text)
        request.sent_text_offset = safe_end
```

## 错误和取消

错误响应应包含稳定的错误类型、面向用户的消息和请求身份。内部堆栈、设备错误和完整输入不应直接暴露给客户端。

取消必须是幂等的。收到第一次取消后，请求进入 cancelling 状态。后续取消只返回当前状态，不重复释放资源。

```text
queued → running → finished
   │        │  └→ failed
   │        └────→ cancelling → cancelled
   └─────────────→ cancelled
```

取消路径必须等待或确认以下对象已经停止使用请求资源。

- 调度器中的请求引用
- runner 即将执行的 batch
- KV cache block
- sampler 的请求状态
- 输出队列和网络发送任务

## usage 和延迟字段

token usage 至少应区分输入 token、生成 token 和总 token。重试、候选序列或内部验证 token 不应在没有定义的情况下混入对外计数。

延迟也要按边界定义。

- queue time 是请求入队到首次获得执行机会的时间。
- time to first token 是请求进入服务到首个可交付 token 的时间。
- inter-token latency 是连续可交付 token 之间的时间。
- end-to-end latency 是请求进入服务到终止事件发送完成的时间。

这些时间可以由服务端记录，客户端测量仍然有价值，因为网络和客户端消费会影响最终体验。

## metrics

metrics 服务的是容量规划、回归检测和故障定位。每个指标都需要声明单位、类型、采集边界和标签。

建议至少覆盖以下类别。

| 类别 | 例子 | 维度要求 |
| --- | --- | --- |
| 请求计数 | 接收、完成、取消、失败 | 按结果类型区分 |
| 队列状态 | 等待请求数、运行请求数 | 当前快照 |
| 延迟 | TTFT、ITL、总延迟 | histogram，定义起止点 |
| token 速率 | 输入、输出、总 token 数 | counter 和窗口速率 |
| 资源 | cache 使用量、空闲量、分配失败 | 绝对值和比例 |
| 执行 | step 时间、前向时间、采样时间 | histogram |
| 通信 | 等待时间、传输量、失败数 | 按通信阶段聚合 |
| 服务状态 | ready、worker 状态、配置版本 | gauge 或 info |

标签必须保持有限基数。请求 ID、完整 prompt 和用户输入不应作为 metrics label。模型身份、服务实例、阶段和结果类型通常可以作为低基数标签。

## API 设计检查项

- 非法输入在 tokenize 和资源分配前被拒绝。
- stream 和非 stream 使用相同的生成语义。
- stop、length、cancel 和 error 都能生成唯一终止状态。
- 服务重启或 worker 失败时，客户端可以区分暂时不可用和请求本身失败。
- metrics 不改变请求调度和执行的正确性。
- API 层不直接操作 KV cache 或修改模型执行状态。
