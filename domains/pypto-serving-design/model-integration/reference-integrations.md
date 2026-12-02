# 现有模型的接入模式

以下模型展示了几种 PyPTO 执行路径。接入目标模型时，根据实际编译入口和运行配置确认支持的能力。

| 参考接入 | 可复用做法 | 路径边界 |
| --- | --- | --- |
| Qwen3-14B | prefill、decode 与 top-k callable 共享一个常驻 L3 Worker。权重和设备 scratch 可跨步复用 | Runner 的 L3 调用用同步 `run`。按编译入口检查实际 decode batch 和固定 padding 宽度，采样入口的形状单独核对 |
| GLM-5.3 | 先冻结请求顺序、长度和分组页表，下发前绑定真实 token，decode 可异步执行并回收 | 每个缓冲槽同一时刻只有一个 owner。decode 输入要接续已确认的 prefill 或 decode 位置 |
| DeepSeek V4 MTP | 末块 prefill 初始化后续 decode 所需的模型状态。融合入口可以依赖设备常驻状态 | Host 提前准备支持普通 decode 与 `K=1` 路径。融合异步回收依据 `K=1` 的实现条件。更大的 `K` 使用其对应执行路径和状态协议 |
| DeepSeek V4 DSpark | 分开声明 prefill 和 decode 的能力，分别管理 checkpoint、中间状态、投机验证和回收 | prefill 回收取决于 `prefill_async`，decode 回收取决于已编译的 `decode_full_fused`。末块 capture 与 bootstrap 可能形成额外依赖 |
| DeepSeek V4.1 | 通过公共 Executor 接口接入组合 Runner，仍可统一返回执行结果和实际缓存容量 | 当前参考 executor 的模型执行路径为同步，组合程序和各阶段资源由其 Runner 协调 |

## 按能力选择路径

1. 从 Qwen 类路径提取最小基线。明确编译产物集合、权重装载和一次完整的 `run` 及结果读取。
2. 若目标要求设备异步下发，像 GLM 路径一样列出准备阶段可冻结的字段和必须延迟绑定的字段。再验证 callable 支持异步提交，Runner 可以独立等待、消费结果和归还缓冲。
3. 若模型在设备上保存跨步状态，像 MTP 或 DSpark 路径一样定义状态的初始化、读写、接受范围和失败恢复。按 speculative 深度或编译变体分别做能力验证。
4. 若同一步包含多个协作程序，明确阶段次序、共享对象以及结果交给上层的时点。统一前向能力以 [模型 ABI](model-abi.md) 中的单次调用要求验收。

在任务证据中分别记录服务侧异步排程、Host 提前准备、L3 异步提交和独立结果回收。四项都要带实际入口和触发条件。这样生成路径可以用同步基线对照，也能说明哪一段已经实现重叠。
