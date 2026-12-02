# 采样、输出和 detokenize

## 采样问题的本质

模型前向产生的是候选 token 的分数。客户端需要的是一个按顺序交付的文本或结构化结果。采样器连接这两个空间，并维护那些会影响后续 token 的状态。

采样器的基本输入包括：

- 每个请求对应的 logits 或候选分数
- temperature、top-k、top-p 等策略
- seed 和随机数状态
- repetition、frequency 或 presence penalty 状态
- stop token 和长度限制
- 可选的 logprobs 或输出约束状态

采样器输出的是“已选择 token”，不是“已经发送给客户端的文本”。

## 采样顺序

采样变换必须有固定顺序，并记录在哪一侧执行。一个通用流程是：

```text
raw scores
  → invalid value handling
  → repetition and frequency penalties
  → temperature
  → vocabulary mask or output constraint
  → top-k / top-p filtering
  → probability normalization
  → random or deterministic choice
  → token and optional logprob
```

不同顺序会产生不同结果。实现必须把顺序写进合同，并用固定 seed 的测试锁定行为。

## batch sampling

批量采样不能依赖请求排列永远不变。每个结果必须带 request id 或稳定的 batch slot。

```python
def sample_batch(logits, states):
    outputs = []
    for row, state in zip(logits, states):
        scores = apply_penalties(row, state.token_history)
        scores = apply_temperature(scores, state.temperature)
        candidates = filter_candidates(scores, state.top_k, state.top_p)
        token, logprob = choose(candidates, state.rng)
        outputs.append(TokenSample(state.request_id, token, logprob))
    return outputs
```

随机数状态属于请求生成状态。重新调度 batch 不应改变同一请求的随机数序列，除非接口明确允许非确定性变化。

## Stop 条件

采样器可以检测结束 token，但完整的停止判断通常还需要 output processor，因为停止序列可能跨越多个 token，或者 token 还没有安全地转换为文本。

建议将判断拆成两层：

- token-level stop 处理结束 token、最大 token 数和采样错误。
- text-level stop 处理停止字符串、结构化输出完成和输出编码边界。

当多个条件同时成立时，终止原因要采用固定优先级，并写入最终响应和内部记录。

## Detokenize

detokenize 将 token 序列增量转换为客户端可以消费的文本。它必须处理：

- 一个 token 产生不完整的多字节字符。
- 特殊 token 是否可见。
- token 合并规则依赖前文。
- 流式响应中不能重复发送已发送文本。
- 停止字符串可能出现在当前增量和此前增量的边界。

```python
def safe_delta(state, new_tokens):
    state.tokens.extend(new_tokens)
    decoded = state.tokenizer.decode(state.tokens, skip_special=True)
    delta = decoded[state.sent_char_offset:]
    if not is_safe_to_emit(delta, state.stop_sequences):
        return ""
    state.sent_char_offset += len(delta)
    return delta
```

实际 tokenizer 可能不能通过字符偏移简单切分，因此应使用 tokenizer 提供的增量解码接口，或保存必要的 token 到字节边界映射。

## 流式和非流式

流式模式在每次安全增量产生时发送事件。非流式模式可以延迟到终止后组装完整结果，但二者必须共享采样、停止和 usage 语义。

输出队列需要处理客户端消费速度慢的情况。背压策略可以是限制每请求输出缓冲、暂停该请求的后续采样，或者在超过策略后取消请求。不能无限制地把已生成文本堆积在 host 内存中。

## 采样验证

- greedy、固定 seed 的随机采样和批量采样有稳定结果。
- top-k、top-p、temperature 的边界值有定义。
- penalty 状态在请求跨 step 后正确累积。
- stop token、停止字符串和最大长度不会重复发送终止内容。
- 流式和非流式返回相同的最终 token 序列。
- logprobs 的 token、概率和位置与输出序列一致。
