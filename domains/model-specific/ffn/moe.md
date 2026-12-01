# MoE

Mixture of Experts 让每个 token 只运行路由选中的一部分专家。路由决定 expert ID 和该路由的合并权重，专家消费隐藏向量并产生同宽度输出。模型还可以为所有 token 执行共享专家分支。

## 建立路由契约

| 字段 | 含义 |
| --- | --- |
| 专家数和每 token 路由数 | 总专家数、选择数、候选分组及层间差异 |
| 打分方式 | router 投影、激活、偏置、分组策略，以及是否存在 token 到 expert 的映射 |
| 合并权重 | 使用哪个分数、何时归一化和缩放，以及共享分支如何加入 |
| 专家权重 | 每个专家的 gate/up/down、量化 scale、逻辑 expert ID 与 rank 对应关系 |

DeepSeek 系列的部分变体按层使用 dense FFN、路由专家和共享专家。DeepSeek V4 路径可从逐层配置确定哈希路由与分数路由。哈希路由时按实际 token ID 和该层映射选专家，仍需按模型定义计算输出权重。对使用 router 偏置的变体分别确认选择分数与最终合并权重。

## 从 token 分发到归并

1. 为每条路由建立 `(原始行号, expert_id, weight)`。同一 token 选两个专家时产生两条记录。
2. 按 expert ID 分组并将隐藏行送给对应专家。分片部署还要记录 expert ID 到设备组的映射。
3. 执行专家 FFN，再按原始行号把输出乘以路由权重并求和。最后按模型定义加入共享专家结果。

例如行 0 路由到专家 2、4，合并权重为 0.7、0.3。行 1 路由到专家 4、7，合并权重为 0.6、0.4。按专家处理时，专家 4 拿到两行，归并时分别回到行 0、1。换序、通信和 padding 后仍使用原始行号和路由权重。

```text
routed_output[row] = sum(weight * expert_output
                         for each route belonging to row)
output[row] = routed_output[row] + shared_output[row]  # 启用共享分支时
```

## 运行约束与验证

专家收到的 token 数取决于路由结果。按预期分布与偏斜样本估算各专家的中间缓冲和尾部耗时。容量不足时按模型允许的方式拆批或处理，保持原路由的选择及权重语义。通信实现见 [Expert Parallel](../../serving-system-design/parallelism/expert-parallel.md)。

对照逐 token 参考，逐项检查 expert ID、归一化和最终输出。覆盖共享专家、空专家、负载倾斜、输入换序和不同 rank 布局。
