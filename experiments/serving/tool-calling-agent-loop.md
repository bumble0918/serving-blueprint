# Tool Calling Agent 闭环

## 触发条件

服务已经能返回单次 `tool_calls`，需要确认真实 Agent 可以执行工具、回传结果并继续多轮生成时，使用本案例。

## 请求闭环

每一轮都保存完整的模型请求和工具执行记录。

```text
user
  → model response with tool_calls
  → tool executor
  → role=tool result with matching tool_call_id
  → next model request
  → final answer or another tool_calls
```

客户端或 Agent 控制器需要决定工具执行顺序、超时、重试和副作用策略。服务负责校验消息顺序、调用 ID、工具名称、参数 JSON 和上下文长度。

## Qwen3 TP4 对照项

Qwen3.8-27B TP4 的工具调用实现包含以下边界。

- 工具定义通过 Chat `tools` 进入 checkpoint chat template。
- `tool_choice` 使用请求级选择策略。
- assistant 工具调用和 `role=tool` 结果在下一轮重新进入模板。
- parser 同时处理 Qwen3 特殊 token、JSON body 和 XML 参数体。
- 流式响应发布工具 ID、函数名和 arguments 增量。
- 完整调用使用 `finish_reason=tool_calls`。
- Thinking 内容通过独立 reasoning 字段返回。
- 工具上下文需要保留 EOS 约束，避免工具结束后生成无界文本。

这些行为依赖 checkpoint tokenizer、chat template 和输出标记。更换模型或模板时，必须重新验证 parser 和消息重放。

## 测试矩阵

至少覆盖以下用例。

| 用例 | 观察项 |
| --- | --- |
| 单工具普通响应 | ID、名称、JSON arguments、终止原因 |
| 跨 chunk 的 SSE 调用 | index、增量拼接、最终参数 |
| 工具结果续接 | tool_call_id、模板消息顺序、下一轮输出 |
| 连续三轮工具调用 | 每轮状态、调用次数、上下文增长 |
| 多工具调用 | 调用顺序、并行策略、每个结果的匹配 |
| 非法参数和截断 | 结构化错误、SSE 终止、资源回收 |
| 工具执行超时 | 工具错误与模型错误的区分、重试策略 |
| 取消后再次提交 | 旧请求状态释放、新请求状态隔离 |

## 性能和观测

Agent 任务需要区分模型调用次数、工具执行耗时和端到端耗时。单轮 TTFT 或 TPOT 不能代替任务级耗时。每轮记录输入 token、输出 token、cached tokens、工具等待、错误和重试次数。

共享前缀场景需要同时记录 Prefix Cache 命中 token 和实际 Prefill 工作量。工具结果通常改变 prompt 尾部，前缀命中长度应按服务端实际 key 和模板输出统计。

## 证据边界

CPU parser 测试可以证明分片解析和 Schema 转换。HTTP mock 可以证明响应渲染和消息校验。真实 Agent 闭环还需要目标设备服务、真实 tokenizer、工具执行器和包外请求记录。没有工具执行和下一轮请求证据时，结果记录为未完成。
