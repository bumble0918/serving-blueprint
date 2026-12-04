# 按真实形状分发任务

## 触发条件

相同算子在不同批形下耗时差异大，或短任务因固定分组反复占用部分核。先区分任务分组、计算量、搬运粒度和其他并发任务带来的区别。 [任务粒度](../../skills/opt-pypto-kernel/002-task-granularity/SKILL.md) · [矩阵映射](../../skills/opt-pypto-kernel/004-matrix-mapping/SKILL.md)

## 对照设计

1. 从实际在线请求窗口取代表形状，用任务与核的时间线查负载不均、尾波和等待。按有效工作映射任务，并验证每个输出或状态的写入边界与覆盖。
2. 分别改变任务分组和搬运粒度。若同时拆小加载区间，额外搬运循环会干扰分组收益判断。比较生成代码中的循环、依赖与内存访问，确认改动符合假设。
3. 在相同设备和工作量下交替比较基线与候选，验证不同形状的快速路径、变长尾部及状态输出。通过独立参考后，再用真实权重和匹配状态比较整图，保留较慢 rank 的结果与关键路径。

## 观察与判断

曾有独立算子变快、整图对应阶段反而变慢的结果。整图需要重新看该任务的实际执行时间、依赖、缓冲和其他核的竞争。保留局部收益和整图反例，按当前任务目标决定是否采用，避免用单算子时间推算线上收益。 [Kernel 优化方法](../../skills/opt-pypto-kernel/references/optimization-methodology.md) · [分层精度验证](../../domains/pypto-serving-design/model-validation/layered-precision-verification.md)
