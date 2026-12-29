# Tool Calling 和 Agent 请求

Tool Calling 把一次文本生成扩展成模型、工具执行器和客户端共同推进的请求协议。服务需要同时维护模型输出状态、工具调用结构和下一轮工具结果，直到本轮回答完成或请求失败。

## 适用范围

本设计适用于 OpenAI 风格 function tools、Anthropic 风格 tool use，以及模型使用特殊 token 或模板标记生成工具调用的服务。具体模型的标记、模板和参数类型规则属于模型适配层，需要在服务能力清单中单独声明。

## 外部协议和内部状态

协议适配层把不同客户端字段转换成稳定的内部表示。内部请求至少需要保存以下内容。

```python
class ToolRequest:
    messages: list[Message]
    tools: list[ToolDefinition]
    tool_choice: ToolChoice
    parallel_tool_calls: bool
    include_reasoning: bool
    stream: bool
```

工具定义至少包含名称、描述和参数 Schema。工具名称必须在一次请求中唯一。服务应在入队前检查工具定义、工具选择策略和历史消息的引用关系。

协议字段和执行能力需要分开处理。客户端携带的未知元数据可以被忽略，服务明确声明不支持的功能需要返回稳定的业务错误，JSON 类型或结构错误需要保留请求校验错误。错误类别不能依赖具体 Pydantic 或 Web 框架版本。

## 工具历史

一轮工具调用通常由以下消息组成。

```text
user request
  → assistant tool_calls
  → tool result for every call_id
  → assistant answer or another tool_calls
```

服务在构造模板前应检查以下不变量。

- `tool_calls` 只能出现在 assistant 消息中。
- 每个 assistant 工具调用 ID 在当前消息中唯一。
- 每个 `role=tool` 消息的 `tool_call_id` 都能匹配一个未完成调用。
- 所有并行调用都收到结果后，历史才能进入下一轮模板。
- 工具参数必须是合法 JSON 对象。
- assistant 工具调用的 `content` 可以为空，但普通消息需要有可渲染文本。

严格服务应拒绝缺少结果的 assistant `tool_calls`。如果某个模型适配选择宽松地丢弃未完成的 assistant `tool_calls`，必须在模型特定兼容合同中声明，记录丢弃计数，并通过历史重放和普通请求回归确认不会掩盖客户端状态错误。

工具结果回传后，模型输入需要重新套用同一 tokenizer、chat template、工具定义和命名空间规则。服务不能只把工具结果拼接到普通文本后面。

## 输出解析状态机

模型输出解析器需要区分 reasoning、普通文本和工具调用三个状态。解析器应使用 token ID 和增量文本共同判断边界，避免特殊 token 被普通 detokenizer 丢弃后无法恢复结构。

```text
reasoning
  ├─ reasoning end → content
  └─ tool start    → tool body
content
  ├─ tool start    → tool body
  └─ stop          → finished
tool body
  ├─ tool end      → completed call
  ├─ next tool     → next call
  └─ truncation    → invalid or incomplete call
```

解析器至少需要覆盖以下情况。

- 工具起止标记跨多个流式 chunk。
- JSON 字符串中的转义字符、嵌套对象和工具标记文本。
- XML 参数值中的工具结束标记文本。
- 参数 Schema 中的本地 `$ref`、字符串、数字、布尔值和空值。
- 生成在工具结束 token 处达到输出上限。
- `parallel_tool_calls=false` 时首个完整调用后的剩余文本。
- 工具调用截断、重复参数、未知工具和非法 JSON。

工具调用只有在外层结束标记到达且参数验证通过后，才能发布为完整 `tool_call`。流式响应可以提前发布 ID、名称和参数增量，但客户端必须能根据 index 将增量重新组合成同一个调用。

## 响应和终止

普通响应应返回 `message.tool_calls` 和 JSON 字符串形式的 `function.arguments`。工具调用完成时使用稳定的 `finish_reason=tool_calls`。流式响应使用 `delta.tool_calls`，并在终止 chunk 中发送对应的结束原因。

如果模型输出了无效调用，服务应结束当前请求并返回结构化错误。错误消息不应包含内部 tokenizer、权重路径或完整原始 prompt。已经开始的 SSE 需要发送协议约定的错误事件和终止帧。

工具调用完成后，模型生成请求已经结束。执行器是否继续下一轮调用属于 Agent 控制器的职责。服务可以提供工具历史回传能力，但不能把外部工具执行假设为设备侧同步操作。

## Thinking 和工具调用

Thinking 内容、工具参数和最终文本需要保持独立边界。对外是否返回 reasoning 由请求字段决定，工具参数解析不能依赖客户端是否选择显示 reasoning。

启用工具调用时，需要明确 EOS 和 stop 的优先级。工具结束后应避免 `ignore_eos` 导致模型继续生成无界尾部文本。工具调用和普通文本的输出预算必须使用同一总长度检查。

## 取消、超时和重试

取消可以发生在模型生成、流式交付、工具执行或工具结果回传之间。服务端至少要维护模型请求状态和 Agent 轮次状态两个边界。

- 模型请求取消后停止新的 batch admission。
- 已提交的设备操作完成或进入故障隔离后才能释放其状态引用。
- 工具执行超时不能被伪装成模型生成错误。
- 重试必须声明是否重新执行外部工具，避免非幂等工具重复副作用。
- 同一个调用 ID 的结果只能提交一次。

## 验证

工具调用能力至少需要以下证据。

1. 普通响应中的单工具调用。
2. SSE 中跨 chunk 的工具调用参数增量。
3. assistant 工具调用和 `role=tool` 结果的多轮续接。
4. 多工具调用以及关闭并行调用后的首个调用终止。
5. Thinking、工具调用、stop、EOS 和输出上限组合。
6. 非法工具参数、截断调用、取消和工具执行错误。
7. 工具调用后服务继续接受普通文本请求。

模型特殊标记、模板和 Schema 解析必须绑定模型、tokenizer、源码、runtime 和权重身份。只有 CPU parser 测试不能证明设备上的 Agent 闭环已经通过。
