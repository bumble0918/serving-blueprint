# OpenAI 兼容边界和协议适配

## 触发条件

OpenAI SDK、LangChain、Azure 客户端或 Anthropic 客户端出现 422、400 或 404，或者同一服务需要同时支持多个 Chat 协议时，先检查边界字段、默认值和路由映射。

## 经验来源

本案例来自 Qwen3.8-27B TP4 服务的 `feat/tp4-openai-tool-calling` 分支，主要实现位于 `pypto-serving-qwen3.8-27B-tp4/serving/api.py`、`serving/engine.py` 和 `serving/tool_parser.py`。案例结论适用于协议边界设计，具体字段仍需按目标客户端复测。

## 边界校验分层

请求处理应按以下顺序进行。

1. 解析 JSON 和字段类型。
2. 忽略允许的客户端扩展元数据。
3. 校验服务声明支持的字段组合。
4. 校验模型、上下文和资源预算。
5. 生成内部请求并入队。

常见客户端会发送 `user`、`repetition_penalty`、`ignore_eos`、`skip_special_tokens`、`spaces_between_special_tokens` 和其他扩展字段。兼容层可以接收这些字段并按能力处理。字段存在但值不支持时返回业务 400。JSON 结构和类型错误保留 422，便于客户端区分请求格式问题和服务能力限制。

## Greedy 服务的采样兼容

引擎只执行 greedy 时，接口可以接受 `temperature`、`top_p` 和 `seed` 以兼容客户端默认请求，同时明确记录实际执行语义。服务应在文档、health 配置和测试中说明这些字段不会启用随机采样。

采样参数的接受与执行应分开验证。测试需要证明客户端默认的 `temperature=1` 可以进入服务，也需要证明实际输出仍符合 greedy 基线。非中性的 `repetition_penalty`、非零 penalty 或未实现的 `n>1` 应在设备执行前拒绝。

## 协议路由

Azure deployment 路径可以把 deployment 标识映射到服务内部模型身份。Anthropic `/v1/messages` 适配层需要分别转换消息、工具、tool result、普通响应和 SSE 事件，并保留客户端请求中的模型名称。

协议适配层应共享同一个内部 Chat 请求和响应对象。每个适配层单独处理认证头、模型标识、usage 字段、终止原因和工具调用增量。

## 验证矩阵

| 客户端 | 请求 | 需要检查 |
| --- | --- | --- |
| OpenAI SDK | 默认采样参数、未知扩展字段、普通 Chat | HTTP 状态、usage、终止原因 |
| OpenAI SDK | tools、多轮 tool result、SSE | 工具 ID、参数增量、`tool_calls` |
| Azure | 两种 deployment 路径、`api-key` | 路由、模型映射、鉴权 |
| Anthropic | `/v1/messages`、`x-api-key` | content block、tool_use、SSE |
| 直接 HTTP | 非法字段和值 | 400、422 和错误对象结构 |

## 证据边界

一次成功的 curl 请求只能证明某个请求形状可用。SDK 兼容性需要记录客户端版本、实际发送 JSON、认证头类型、返回字段和流式事件。协议路径通过不能证明 Agent 多轮工具闭环通过。
