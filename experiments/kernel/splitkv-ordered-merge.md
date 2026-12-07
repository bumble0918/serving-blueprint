# SplitKV 有序归并

## 触发条件

分页 Attention 的长上下文 Decode 受 KV 页扫描或归并主导，短查询缺少足够的并行工作。确认是页数据准备、局部 Attention 还是归并限制关键路径。 [分页 Attention](../../domains/serving-system-design/memory/paged-attention.md) · [归约分解](../../skills/opt-pypto-kernel/006-reduction-decomposition/SKILL.md)

## 对照设计

1. 以当前页遍历和归并为对照，分片计算局部最大值、归一化分母和加权输出。按已验证的页序和精度边界归并，分别测试预取和新的累加顺序。控制 mask 和重复页读取。
2. 固定 KV 内容，覆盖短历史、长历史、部分首尾页和不同有效查询行。检查最大值更新、FP32 累加、已有舍入边界，以及 masked 页对分子和分母的影响。
3. 先比较算子，再用固定请求和状态回放真实路径。投机解码开启时分别替换 Target 与 Drafter，核对 logits 或分数、提案、接受长度和最终输出，查找第一处差异。

## 观察与判断

分片归并存在固定成本，收益随页数和查询形状变化。改变局部累加可能单独通过算子容差，却在下游改变提案或输出。阈值取自当前制品的交叉测量，采用范围由整模正确性和同负载收益决定。 [流式状态](../../skills/opt-pypto-kernel/005-streaming-state/SKILL.md) · [数值等价](../../skills/opt-pypto-kernel/015-numerical-equivalence/SKILL.md)
