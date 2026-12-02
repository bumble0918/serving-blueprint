# Token Embedding

Token Embedding 将离散的词表 ID 变成主干可计算的向量。设词表大小为 `V`、隐藏宽度为 `D`，权重表 `E[V, D]` 的第 `i` 行为 token `i` 的向量。将本步 `R` 个有效 token 打包后，查表输出 `[R, D]`，行顺序沿用输入的请求和位置映射。

```python
def embed(token_ids, table):
    vocab_size = len(table)
    assert all(0 <= token_id < vocab_size for token_id in token_ids)
    return [table[token_id] for token_id in token_ids]
```

## 权重、词表与分片

- 权重索引须与 tokenizer 的词表 ID 一致，包括新增 token、特殊 token 和实际可用词表范围。实现可将词表补齐到对齐宽度，采样只允许真实词表的 ID。
- LM head 通常将隐藏向量映射回词表分数。若 checkpoint 定义共享权重，查表和输出投影使用同一逻辑表。若两者独立，分别装载和验证。
- 词表并行时每个 rank 持有部分词表行。查表只读取该 rank 拥有的 ID，再按调用约定合并局部结果。若沿隐藏维切分，则明确后续层使用隐藏分片还是拼接后的向量。

## 推理中的状态

基础查表只依赖当前 ID。Prefill 分块和 decode 复用同一权重规则。绝对位置与输入行一起传给后续层。样本复用、padding 和请求换序后，仍按各自的 token ID 和位置取得向量。使用条件查表的模型还要核对各层历史，见 [Engram](engram.md)。

以小词表验证重复 ID、首尾真实 ID 和越界输入。对照单 rank 与分片执行的输出，检查补齐的词表行的采样屏蔽，以及共享 LM head 的 logits。
