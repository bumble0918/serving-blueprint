# Linear Attention

递推式 Linear Attention 将前序 token 的信息写入固定形状的状态。下一个位置更新状态并读取当前结果，单步的历史读写量取决于状态形状。Gated DeltaNet（GDN）和 Kimi Delta Attention（KDA）属于这一类，它们的门控、状态布局和更新顺序由具体模型决定。

## 递推与形状

以单个状态头的一种简化写法为例，`S[d_k, d_v]` 表示历史状态，`k[d_k]`、`q[d_k]` 和 `v[d_v]` 来自当前 token。先衰减已有状态，再用当前预测误差更新。

```text
decayed       = decay * S
prediction    = transpose(k) @ decayed
S_next        = decayed + beta * outer(k, v - prediction)
output        = transpose(q) @ S_next
```

`decay` 可以是标量或按模型定义广播到状态维度。GDN/KDA 的实际实现还可能使用短卷积、归一化及输出门控。为每层记录状态头数、维度、dtype、卷积历史长度和初始值。短卷积历史与递推矩阵分别持久化和恢复。

## Prefill 与 Decode

- Prefill 可以批量计算 chunk 中的输出和末状态。每个 chunk 以本请求上一步的状态作为起点。打包多个请求时要在行边界切换状态，屏蔽 padding 对状态的更新。
- Decode 从已确认的末状态推进一个 token。若多个候选被同时验证，保留可供提交的状态快照或从已确认状态重放接受的前缀。
- Prefix 命中时同时取得对应位置的递推和卷积状态，再续算其后的 token。实现可以按若干 token 建 checkpoint，记录保存的是处理到哪个绝对位置的状态。

Qwen3.5 的部分层使用 GDN，GLM-5.3 的部分层使用 KDA。两者与其它 attention 层各自维持状态，组合规则见 [Hybrid Attention](hybrid-attention.md)。

验证同一输入按 token 和不同 chunk 划分得到的末状态与下一 token 分数。覆盖卷积历史尚未填满、checkpoint 续接、打包请求换序和投机回滚。
