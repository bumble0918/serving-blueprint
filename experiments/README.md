# 案例

这里的案例从优化反馈中提炼可复用的实验设计、观察和反例。使用时按症状选取案例，再沿对应的诊断、实现和验收链接执行。

## Serving

| 症状 | 案例 |
| --- | --- |
| 已准入请求等不到下一块 Prefill，或快结束的流被长 Mixed 批拖延 | [运行优先与 Mixed 批尾延迟](serving/mixed-batch-tail-latency.md) |
| 两批之间的空档包含可提前完成的 Host 工作 | [异步下发与状态交接](serving/async-dispatch-state-handoff.md) |
| 每步重复构造相同 L3 实参 | [稳定的 L3 参数绑定](serving/stable-task-args.md) |
| 每步按容量清零、打包或重建页表 | [按有效范围准备 Host 输入](serving/incremental-host-preparation.md) |
| 设备结果已完成，逐 token 发布仍耗时 | [增量输出发布](serving/incremental-output.md) |
| TPOT 或 TTFT 差距无法定位到具体阶段 | [请求级 Host 与 Device 归因](serving/request-latency-attribution.md) |
| SDK 默认字段、协议路径或工具调用兼容性异常 | [OpenAI 兼容边界和协议适配](serving/openai-compatibility-boundary.md) |
| 单次工具调用已通过但 Agent 多轮续接未验证 | [Tool Calling Agent 闭环](serving/tool-calling-agent-loop.md) |
| Prefix Cache 命中率和 TTFT 收益无法对应 | [Prefix Cache 命中率和实际收益](serving/prefix-cache-hit-rate-and-cost.md) |
| TP4 并发提升后出现排队、容量或算子错误 | [TP4 并发、编译 batch 和容量边界](serving/tp4-concurrency-and-capacity.md) |
| Qwen3.8-27B TP4 启动和环境复现问题 | [Qwen3.8-27B TP4 部署环境复现](serving/qwen38-tp4-deployment.md) |
| Chat 请求输出预算、上下文拒绝和服务 cap 行为不一致 | [Chat 输出预算与上下文边界](serving/chat-output-budget-and-context.md) |
| Qwen3.8 TP4 thinking 和工具历史兼容策略 | [Qwen3.8 API 兼容边界](serving/qwen38-api-compatibility.md) |

## Kernel

| 症状 | 案例 |
| --- | --- |
| 小批或变长验证在 padding 行上执行大量计算 | [动态有效行与变长批次](kernel/dynamic-active-rows.md) |
| 长上下文 Decode 的 Attention 页扫描占据关键路径 | [SplitKV 有序归并](kernel/splitkv-ordered-merge.md) |
| 长 Prefill 中连续分块反复等待准备或搬运 | [Prefill 分块流水与复用](kernel/prefill-tile-pipeline.md) |
| 短任务成波分发，独立算子加速未传到整图 | [按真实形状分发任务](kernel/shape-aware-task-dispatch.md) |
| 长 Prefill 尾块或前缀复用后偶发 NaN / 非法 logits，单算子复现正常 | [设备端标量元数据缓存一致性与尾块填充](kernel/scalar-metadata-cache-coherency.md) |

## 实验记录

案例正文保留触发条件、对照和验证方法、代表性观察与适用边界。复测时从当前任务取得负载、软件版本和制品身份，并将逐请求结果、原始计时、配置与采用决定写入对应反馈。一个候选可以分别得到局部、整图和在线结论。 [Serving 优化工作流](../scenarios/serving-optimization/workflow.md) · [反馈记录](../feedback/README.md) · [内容维护约定](../docs/content-conventions.md)
