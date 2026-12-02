# 入门

先读取仓库根目录 [workflow.md](../workflow.md)，再阅读 [场景索引](scenario-index.md)，选择最接近当前任务的场景。

进入场景后，先读取该场景目录的 `input_spec.yaml`、`goal.md`（如适用）和 `workflow.md`，再沿场景文档给出的路径查找诊断、领域知识、实现指导和验证要求。需要外部引擎实现时读取任务提供的只读参考 module，需要 CANN、PyPTO 软件栈、serving、kernel 或 profiling 操作流程时读取 `skills/`，并按需使用 `scripts/`。自动生成的 serving 交付包先运行 `python -m validation.serving.run_serving_validation`，再按场景要求决定后续验证或报告输出。

如果任务是 Serving 性能测评，进入 [Serving Benchmark 诊断](../diagnostics/serving-benchmark.md) 和 [Serving Benchmark 工作流](../scenarios/serving-optimization/workflow.md)，先填写服务、P/D 模式、负载和验收合同，再只加载 `validation/performance/serving-benchmark/` 中当前阶段的资料。不要在尚未确定瓶颈前加载全部优化卡。

每次实际尝试都应记录任务目标、模型和环境身份、负载、观察、修改、结果及未验证部分。
