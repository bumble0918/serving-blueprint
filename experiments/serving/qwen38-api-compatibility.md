# Qwen3.8 API 兼容边界

## 适用范围

本案例只适用于 `co-agent-serving/Qwen3.8-27B` PR #15 及其后续实现。它记录 Qwen3.8 TP4 的模型模板和 API 兼容策略，不是通用 Serving 合同。

## 兼容策略

- `reasoning_effort=none` 在客户端未显式设置 `enable_thinking` 时关闭 thinking。
- 后端不接受的 `reasoning_effort=high` 规范化为 `xhigh`。
- 模板化前丢弃未完成的 assistant `tool_calls`，不伪造 `role=tool` 结果，并记录丢弃计数。

## 验证要求

需要绑定 Qwen3.8 tokenizer、模板、源码提交、runtime 和权重身份，覆盖 thinking 状态、显式冲突优先级、别名规范化、孤立工具历史、丢弃计数和普通请求回归。没有目标设备证据时只能记录为未完成或不确定。
