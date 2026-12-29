# Chat 输出预算与上下文边界

## 触发条件

OpenAI 兼容 Chat 请求允许 `max_completion_tokens` 或旧字段 `max_tokens` 大于服务默认输出 cap，或者工具调用请求在长上下文下被错误接受、错误拒绝或静默截断时，使用本案例。

## 机制

服务必须维护两个长度：

```text
requested_output = client max_completion_tokens / max_tokens
effective_output = min(requested_output, server_output_cap)
```

在 chat template 生成真实 prompt token 数后，先检查 `prompt_tokens + requested_output <= context_limit`。检查通过后才计算 `effective_output`，并将它传过 API、replica router、engine、scheduler 和 KV admission。

## PR #15 证据

`co-agent-serving/Qwen3.8-27B` PR #15（合并提交 `de31429`，实现提交 `9baeec7`）将 Chat 输出字段的 schema 上限从固定 `MAX_OUTPUT_TOKENS` 改为正数校验，把服务 cap 作为显式参数贯穿 API、router、engine 和 scheduler。scheduler 在裁剪前检查完整请求预算，之后才使用 cap 进行 admission。

回归覆盖：请求预算等于 cap、超过 cap 但仍在 context 内、流式和非流式 Chat，以及刚好超过 context 时返回 400。`max_completion_tokens` 与 legacy `max_tokens` 同时出现时，当前实现优先前者而不是返回互斥字段错误。该行为证据绑定 Qwen3.8-27B 的 tokenizer、context 和 runtime，迁移到其他服务时必须重新验证。

## 证据边界

API 单元测试可以证明字段校验、预算传播和错误顺序。目标设备上的 Chat、工具调用、流式响应和长上下文回放，才能证明完整服务行为；没有设备证据时不要声称 KV 容量或性能收益。
