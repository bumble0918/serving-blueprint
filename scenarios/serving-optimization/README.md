# 已有代码优化

通过 profiling、瓶颈分析和优化迭代改善已有 PyPTO Serving 实现。场景入口把服务合同、端到端诊断、服务领域卡、kernel 领域卡、实现指导、验证和反馈串成一条链路。

## 使用路径

1. 根据负载和现象选择本目录或 `patterns/` 下的场景。
2. 读取关联的 `diagnostics/` 条目，先证明瓶颈属于请求、Host、runtime、通信、device 或 kernel 层。
3. 选择一个 `domains/` 优化卡，并读取对应 `implementations/`。
4. 按 `workflows/pypto-optimization.md`、`workflows/baseline-acceptance.md` 和场景链路实施。
5. 用 `validation/` 检查 correctness、performance、资源和交付，再在 `feedback/` 记录决定。

## 场景路由

| 场景 | 先读诊断 | 常用领域 |
| --- | --- | --- |
| decode 间隙 | `diagnostics/decode-idle.md`、`diagnostics/pypto-serving-profiling.md` | `domains/04-runtime/host-device-overlap.md`、`domains/03-scheduling/continuous-batching.md` |
| 长短混合和 chunk | `diagnostics/mixed-prefill.md` | `domains/03-scheduling/prefill-budget.md`、`domains/08-compilation/shape-buckets.md` |
| batch churn 和大状态 | `diagnostics/state-maintenance.md`、`diagnostics/accuracy-state.md` | `domains/06-state/`、`domains/05-memory/` |
| 多卡和通信 | `diagnostics/comm-stall.md`、`diagnostics/pypto-serving-profiling.md` | `domains/10-parallel-comm/`、`domains/11-distributed/` |
| device operator 热点 | `diagnostics/kernel-bottleneck.md` | `domains/09-kernels/` |
| 编译、容量和依赖 | `diagnostics/compile-runtime.md` | `domains/04-runtime/`、`domains/08-compilation/` |
| baseline、vLLM benchmark 或 AISBench 异常 | `diagnostics/serving-benchmark.md` | `references/serving-optimization-catalog.md`、`validation/accuracy-evaluation.md` |
| Serving 性能测评 | `diagnostics/serving-benchmark.md` | `workflows/serving-benchmark.md`、`validation/serving-e2e.md` |

## 关联目录

具体内容按上述路径关联 `diagnostics/`、`domains/`、`implementations/`、`workflows/`、`validation/`、`feedback/` 和 `experiments/`。

性能测评只按当前阶段加载 [Serving Benchmark 参考资料](../../references/serving-benchmark/README.md)：合同和预检、固定长度、AgentX 轨迹或结果分析。固定长度场景是诊断代理；正式性能和验收回到同一份 AgentX/服务合同。
