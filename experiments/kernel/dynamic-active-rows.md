# 动态有效行与变长批次

## 触发条件

Trace 显示实际工作的行数远小于物理容量，且投影、归约或搬运仍在处理 padding。检查工作量是否来自请求数、Prefill 分块、每请求验证宽度或编译对齐。 [Kernel 瓶颈诊断](../../diagnostics/kernel-bottleneck.md) · [有效工作裁剪](../../skills/opt-pypto-kernel/022-active-work-pruning/SKILL.md)

## 对照设计

1. 对每次调用记录有效请求数、各请求有效行、对齐后行数和预分配容量。用真实批次记录核对哪些形状出现在待优化的请求窗口。
2. 将本轮逻辑范围贯通到编排和 Kernel。仅在算子合同要求的位置做对齐，逐个核对生产者、消费者、尾部 mask、共享缓冲读写方向和通信范围。
3. 用固定状态回放空边界、最小批、尾块、满批、跨档位与 Mixed。覆盖可变接受长度及后续一步状态。用独立参考比较有效输出，并检查无效行是否会写入其他请求的状态。

## 观察与判断

裁掉上游 padding 会暴露下游历史写入边界。小批短生成通过之后，长 Prefill 接 Decode 仍可能触发越界。用设备错误中的 task 身份和生成的地址范围定位仍按旧容量访问的消费者。

先证实目标算子的实际工作量和整轮设备时间下降，再确认在线批形覆盖。对不同形状分别记录固定成本和尾部代价。 [分层精度验证](../../domains/pypto-serving-design/model-validation/layered-precision-verification.md) · [Kernel 测量](../../skills/opt-pypto-kernel/references/profiling-playbook.md)
