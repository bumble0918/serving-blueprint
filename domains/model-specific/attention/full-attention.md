# Full Attention

全量因果 attention 的每个 query 访问本请求中从起点到该 query 位置的所有有效历史。执行可按页或按块遍历，最终结果须对应同一组可见 key、value 和位置编码。

## 计算与形状

采用 `X[R, D]` 表示本步的有效 token 行。Q、K、V 投影后通常分别为 `[R, H_q, D_k]`、`[R, H_kv, D_k]`、`[R, H_kv, D_v]`。对每个 query 头先按相应的 KV 头取历史，再应用因果 mask 和位置编码。

```text
scores[p, j] = dot(q[p], k[j]) × scale + mask[p, j]
out[p]       = sum_j softmax(scores[p, :])[j] × v[j]
```

`mask` 屏蔽其它请求、未来位置和 padding。MHA 常有 `H_q = H_kv`。GQA 将若干 query 头映射到同一个 KV 头。MQA 使用单个 KV 头。以 8 个 Q 头和 2 个 KV 头的连续分组为例，头 0 到 3 读取 KV 头 0，头 4 到 7 读取 KV 头 1。具体映射须与投影排列和分片布局一致。

## 状态和分块

历史因果 K/V 只计算一次，此后每步读历史并写入本步新增位置。普通 K/V 的每 token 每层字节数为 `H_kv × (D_k × bytes_k + D_v × bytes_v)`，实际容量还要计入 rank 复制、页尾、量化 scale 和 metadata。若使用 latent 缓存，按 [MLA](mla.md) 的状态内容单独计算。

一个请求的 prefix 已计算位置 `[0, 4)`，新 chunk 计算位置 `[4, 6)`。query 4 可以读取位置 0 到 4，query 5 可以读取位置 0 到 5。分页映射控制物理读取，绝对位置控制模型语义。RoPE 的旋转位置、缩放规则和长度约束沿用 checkpoint。

## 验证

使用同一输入比较完整 prefill、跨页 chunk 和后续 decode。检查跨请求 mask、GQA 头映射、长位置与页尾。在相同可见集合下核对浮点误差，另行记录截断、滑窗或稀疏改动带来的语义变化。
