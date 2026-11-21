# 入门

先读取仓库根目录 [SKILL.md](../SKILL.md)，再阅读 [场景索引](scenario-index.md)，选择最接近当前任务的场景。

进入场景后，沿场景文档给出的路径查找诊断、优化领域、实现指导、工作流和验证要求。需要 PyPTO serving、kernel 或 profiling 方法时，读取 `references/` 下的对应方法目录，并按需使用 `scripts/`。

如果任务是 Serving 性能测评，进入 [Serving Benchmark 诊断](../diagnostics/serving-benchmark.md) 和 [Serving Benchmark 工作流](../workflows/serving-benchmark.md)，先填写服务、P/D 模式、负载和验收合同，再只加载 `references/serving-benchmark/` 中当前阶段的资料。不要在尚未确定瓶颈前加载全部优化卡。

每次实际尝试都应记录任务目标、模型和环境身份、负载、观察、修改、结果及未验证部分。
