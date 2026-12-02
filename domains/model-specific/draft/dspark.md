# DSpark

DSpark 的 draft 主干在一次前向中为一组后续位置产生候选分数。轻量 Markov 头再按位置顺序引入前一个选中 token 对当前分数的影响。目标模型的因果验证决定最终接受哪些 token。

## 目标模型与 Draft 的交接

| 交接项 | 要确认的内容 |
| --- | --- |
| 目标 hidden state | 采集层、绝对位置、聚合或投影规则，以及布局和 dtype |
| Draft 的上下文 | 从目标 hidden 构造并保存的上下文状态，和 query block 的可见范围 |
| Query block | anchor、占位输入与预测位置的对应关系 |
| 分数和词表 | Draft 的 LM head、词表映射、Markov 分数规则，以及可选的置信度输出 |
| 请求状态 | 下轮 anchor、上下文进度和可安全复用的缓存范围 |

Prefill 时收集所需的目标 hidden，并按 draft 模型要求建立上下文 K/V。请求已有目标前缀命中时，另行确认 draft 所需的目标 hidden 或上下文状态是否可恢复，缺少时按模型约定重算。

## 一轮执行

```text
目标已确认的上下文 + anchor
  → 组装 query block，运行 draft 主干
  → 从左到右加入 Markov 分数并选择候选
  → target 验证候选前缀
  → 更新 anchor、位置和 draft 的有效上下文范围
```

预测位置有不同入口约定。以 anchor 自身用于预测首个候选的布局为例，`K` 个候选使用一个 anchor 和 `K - 1` 个占位输入，总共 `K` 个 query 位置。另一些 checkpoint 格式使用 anchor 后跟 `K` 个填充位置。生成 ABI 时用表格对齐输入位置、候选位置和目标验证行，分别记录有效行与 padding。

块主干形成各位置的基础分数。Markov 头以之前选出的 token 为条件，依次修正之后的位置。候选产生后，目标依据实际支持的采样与验证协议提交。按 [Draft 与目标模型验证](README.md) 处理纠正 token、接受长度与被拒绝的位置。只将确认有效的目标 hidden 和上下文状态用于下轮。

## 验证

对照实际 checkpoint 核对首轮 bootstrap、草拟块的预测位置、Markov 头的顺序及词表映射。测试分块 prefill、目标前缀命中而 draft 状态缺失、全接受与拒绝回滚，再比较后续普通 decode。候选长度和置信度仅用于各自实现明确支持的策略，目标验证始终决定交付结果。
