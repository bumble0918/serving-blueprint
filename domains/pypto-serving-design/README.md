# PyPTO Serving 设计

本目录指导 Agent 将输入 spec 指定的模型编译为 PyPTO 程序，用 ModelRunner 将服务侧 batch 映射到程序 ABI，再交给常驻的 L3 `DistributedWorker` 执行。请求接纳、调度和输出协议沿用[通用推理服务设计](../serving-system-design/README.md)。

```text
外部 checkpoint + 目标 PyPTO 环境 + serving spec
  → 模型 ABI、权重布局和 rank 拓扑
  → 编译入口与常驻 Worker
  → ModelRunner 绑定每步参数
  → 同步执行或异步提交
  → 交付有效输出与已确认的状态进度
```

| 当前工作 | 读取 | 产出 |
| --- | --- | --- |
| 从 spec 确定模型入口 | [模型 ABI](model-integration/model-abi.md) | 每个入口的参数、形状覆盖、状态和能力表 |
| 从 checkpoint 启动真实执行环境 | [编译与装载](model-integration/compile-and-load.md)、[DistributedWorker](runtime/distributed-worker.md) | 编译身份、实际 rank 映射和各缓存池可用容量 |
| 接入服务侧 batch | [ModelRunner](model-integration/model-runner.md)、[TaskArgs 与缓冲](runtime/task-args-and-buffers.md) | 输入参数映射、有效输出映射和同步执行证据 |
| 接入设备异步下发 | [异步下发](runtime/async-dispatch.md) | 在途所有权、同步对照、取消与失败回收证据 |
| 生成 serving profile | [Serving Profile](profile/README.md)、[异步下发](runtime/async-dispatch.md) | serving trace、Simpler Host STRACE、身份关联和 Host 时间轴 |
| 验证 PyPTO 模型精度 | [模型精度验证](model-validation/README.md) | 组件数值、整网状态和完整数据集的分层精度证据 |
| 审查候选路径 | [现有模型的接入模式](model-integration/reference-integrations.md) | 与目标产物和 runtime 对齐的能力判断 |

先用真实权重跑通同步基线，再在同一 ABI 上加入 spec 所需的并行、动态形状与异步能力。每项能力分别记录已编译、已在目标设备验证、未覆盖或受限的情况。最终回到[验证流程](../../validation/README.md)，将结果绑定到同一权重、编译产物、runtime 和 rank 拓扑。

模型精度验证使用独立的三层路径。先验证组件和算子数值，再验证 PyPTO 整网、ModelRunner、DistributedWorker 和状态续接，最后验证输入指定的完整数据集。Serving API 和性能验证继续使用仓库根目录的 `validation/serving/` 与 `validation/performance/`。
