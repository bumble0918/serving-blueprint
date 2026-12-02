# MLA

Multi-head Latent Attention 让多个 attention 头共享一份低秩 KV 表示。避免对每个历史 token 持久化所有头展开后的 K/V，是它改变推理状态容量的原因。KV 的表示与历史可见集合分别由模型定义，MLA 可以与全量、滑窗或稀疏读取组合。

## 投影和缓存

一种常见的分解使用每 token 潜向量 `c[D_c]` 及单独的旋转位置分量 `k_pos[D_p]`。第 `h` 个头的内容 key 和 value 分别由 `W_k[h] @ c` 和 `W_v[h] @ c` 得到。其 query 也有内容和位置分量。

```text
score_h(p, j) =
    dot(q_content_h[p], W_k[h] @ c[j]) +
    dot(q_pos_h[p], k_pos[j])
```

在对应布局满足线性代数等价时，可将 `W_k[h]` 吸收到 query 侧的变换，把 value 投影移到 latent 加权和之后。逐项核对归一化、旋转、偏置和量化的位置。最直接的参考前向可以先展开 K/V，再与缓存 latent 的实现对照。

## 实施约束

- 分开记录 query rank、latent rank、旋转维度、value 宽度和缓存元素类型。某些变体会共享位置分量，或使用不同的压缩布局。
- 为每层明确定义实际写入的缓存字段。若候选 K/V 由索引选择，另记录索引状态及其逻辑位置，详见 [Sparse Attention](sparse-attention.md)。
- Prefill 和 decode 可以采用不同前向分解。它们必须为相同 token 位置生成兼容的缓存状态，并按同一规模与位置约定读取。

用已有 KV 加上两步单 token decode 对比显式展开参考和 latent 路径。逐项检查位置分量、缓存宽度、投影前后误差和 rank 合并。
