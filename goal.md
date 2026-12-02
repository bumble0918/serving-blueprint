# Serving Blueprint Task 目标

根据 `TASK_INPUT`，生成一份独立的 PyPTO 模型推理服务包，或以任务指定的已有 serving 源码为基线优化已有服务，完成输入指定的功能、性能、精度和隔离部署验收。

开始前读取仓库根目录的 `AGENTS.md`、`workflow.md`、`serving_spec.yaml` 和 `goal.md`，再读取当前仓库中当前场景所需的 workflow、diagnostics、domains、implementations、references 和 validation。

真实模型权重、tokenizer、PyPTO 运行环境、Simpler、PTOAS、pto-isa、vLLM-Ascend、设备分配和交付目录都从 `TASK_INPUT` 读取。核对实际加载路径和版本，不把实体资源复制进仓库或 Workspace。

明确 `task.mode` 为 `generate` 或 `optimize`。`optimize` 先复现并审计任务指定的已有 serving 源码，再在业务候选编辑面实施优化。输入、参考源码、比较器、Blueprint 和只读参考不属于候选编辑面。

`model.execution_mode` 为 `unified` 时，模型入口必须在同一次设备模型调用中支持 pure prefill、pure decode 和输入要求的 mixed batch。为 `separate` 时分别实现 prefill 和 decode 入口。逐项验收 `execution_batch_sizes` 中每个 DP replica 的真实请求 B，不用 HTTP 并发、小 batch 轮转或逐请求网络循环替代。

服务必须按输入实现真实权重分片、状态所有权、连续批处理、KV/prefix cache、sampling、HTTP/SSE、增量输出、取消、EOS、错误回收和启用的 speculative decoding。使用 PyPTO JIT 分层和实际 DistributedWorker。最终服务包不得依赖 Blueprint、vLLM、pypto-serving、pypto-lib 源码或 Torch fallback。

通过根 `workflow.md` 选择场景，再按场景工作流执行。以下是本任务的里程碑。

```text
输入预检
→ generate/optimize
→ 初步正确性
→ PyPTO baseline
→ vLLM-Ascend baseline
→ profiling
→ Serving/Host 候选
→ 模型/Kernel 候选
→ clean A/B
→ 完整数据集精度
→ 独立部署
→ 中文 HTML 报告和交付
```

性能合同、采样、prefix cache、预热、请求数、重复次数、TTFT/TPOT 统计量和阈值全部读取 `TASK_INPUT`。逐点 TTFT/TPOT 必须满足输入的 `performance.max_slowdown`，不能用吞吐覆盖失败指标。准确率读取 `accuracy.score_threshold_percent`，不能修改 reference、阈值或输入来获得通过。

性能不足时先使用真实请求到设备的 profiling 归因，区分 Host、runtime、通信、device、pure P、pure D、mixed、draft、verify 和 restore，再选择对应 serving 或 PyPTO kernel 机制。每个候选记录假设、编辑面、源码/runtime 身份、原始 profile/benchmark、正确性、资源、前后指标和采用或回退理由。

最终证据必须绑定同一最终制品，写入 `evidence/final/summary.json`，并满足当前场景和交付工作流定义的验收条件。
