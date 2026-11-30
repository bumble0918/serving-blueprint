---
name: serving-blueprint
description: 通过场景、诊断、优化机制、实现指导、工作流和验证规则，指导 Agent 完成 PyPTO Serving 与 PyPTO kernel 的生成、诊断、性能优化和交付。
---

# Serving Blueprint

本 Skill 是仓库根目录的 Agent 入口。它把 serving 系统设计、端到端 profiling、PyPTO kernel 优化和验收知识路由到当前任务。读取本文件后，只继续读取与当前场景相关的 references、scenarios、diagnostics、domains、implementations 和 workflows。

## 工作顺序

1. 读取任务的目标、负载、质量要求、设备拓扑、源码和版本合同。
2. 选择场景。优先查看 [场景索引](docs/scenario-index.md) 和 `scenarios/` 下的对应说明。
3. 冻结正确性、性能、资源和交付边界。记录源码、权重、工具链、设备、请求、状态、缓存和统计口径。
4. 建立通过原始正确性门禁的稳定 baseline。保留输入、参考结果、计时样本和失败证据。
5. 端到端性能问题先进入 [服务 profiling 诊断](diagnostics/pypto-serving-profiling.md) 和 [测量与 profiling 合同](references/measurement-and-profiling.md)，再采集请求、调度、runtime、Host 和 device 证据。
6. 根据真实瓶颈选择一个 [诊断](diagnostics/README.md)、一个 [优化领域卡](domains/README.md)、一个 [实现指导](implementations/README.md) 和一个 [验证规则](validation/README.md)。
7. 按 [服务与 kernel 优化工作流](workflows/pypto-optimization.md) 每轮只改变一个独立变量，先验证受影响的正确性和状态，再用相同合同做干净 A/B 测量。
8. 根据证据接受、拒绝、回滚或标记未决。保留失败、无收益和不适用结果。
9. 在 `feedback/` 记录尝试，在 `experiments/` 沉淀经过审阅且可复用的案例。

## 按问题选择资料

| 当前问题 | 先读取 | 下一步 |
| --- | --- | --- |
| 服务入口、状态、batch、缓存或交付设计 | `scenarios/serving-optimization/`、`domains/03-scheduling/`、`domains/06-state/`、`implementations/` | 先冻结服务合同和状态 ABI |
| TTFT、TPOT 或 throughput 原因不明 | `diagnostics/pypto-serving-profiling.md`、`diagnostics/e2e-trace.md`、`workflows/pypto-optimization.md` | 采集请求到设备的关联 trace |
| Host、调度、异步提交或状态维护占用时间 | `diagnostics/`、`domains/03-scheduling/`、`domains/04-runtime/`、`domains/06-state/` | 做服务级候选并重新测量 |
| device trace 已证明 operator 是关键路径 | `diagnostics/kernel-bottleneck.md`、`domains/09-kernels/`、`domains/10-parallel-comm/` | 进入 kernel 方法选择 |
| 编译、依赖、容量或 buffer 复用导致停顿 | `diagnostics/compile-runtime.md`、`domains/04-runtime/`、`domains/08-compilation/`、`domains/09-kernels/` | 检查生成代码、资源和实际等待 |
| 结果正确但性能收益不稳定 | `references/measurement-and-profiling.md`、`workflows/baseline-acceptance.md` | 重做匹配 baseline、控制状态和统计口径 |
| 需要 Serving 性能测评或 AgentX/AIPerf 结果 | `diagnostics/serving-benchmark.md`、`workflows/serving-benchmark.md` | 按需读取 `references/serving-benchmark/`，先确认 P/D 部署模式 |
| 需要最终验收或交付 | `validation/`、`workflows/model-serving-lifecycle.md`、`workflows/baseline-acceptance.md` | 绑定同一制品的 correctness、performance 和 delivery 证据 |

## 服务级路径

服务优化至少覆盖以下事实。

- 服务合同包含模型、权重、tokenizer、请求 API、普通和流式输出、sampling、EOS、停止、取消、并发、到达率、prefix reuse、chunk、拓扑和资源预算。
- execution batch、HTTP 并发、在途请求、verification 行、DP replica 和编译 bucket 分开记录。
- unified（P/D 混合）模式必须在一次设备模型调用中覆盖纯 prefill、纯 decode 和合同要求的 mixed batch。separate（P/D 分离）模式分别验证 prefill 和 decode，并额外记录 handoff、状态传输、链路和两侧容量平衡。两种模式分别建立 baseline。
- KV、递归、卷积、prefix 和 speculative state 必须拥有明确的提交、回滚、取消、复用和失败清理协议。
- Host timeline、device whole-graph timing、kernel/PMU timing 和理想调度估算分别标注，不能互相替代。
- 正式 benchmark 关闭诊断插桩。诊断 trace 只用于提出和检验假设。

服务级方法分布在 `scenarios/serving-optimization/`、`diagnostics/`、`domains/`、`implementations/`、`workflows/` 和 `validation/`。 [服务优化方法目录](references/serving-optimization-catalog.md) 只作为跨目录索引，包含环境栈、vLLM benchmark、AISBench、显式 serving profile、Host STRACE、连续 batching、chunked prefill、prefix cache、device sampling、通信域复用和 NZ weight 的路由。

## Kernel 路径

Kernel 优化遵循以下循环。

```text
冻结 operator 合同
→ 正确稳定的 baseline
→ 从任务调度到 kernel 的 profiling
→ 选择一个机制
→ 隔离候选
→ 原边界正确性
→ 原计时合同 A/B
→ 更新瓶颈
```

Kernel baseline 可以来自 PyPTO、原生实现或其他框架。需要记录真实 callable、输入和状态、有效工作量、布局、dtype、参考、比较器、编译器、runtime、设备、warmup、rounds、计时边界和统计量。局部 kernel 计时不能直接代替 serving TTFT 或 TPOT。

使用 `domains/09-kernels/` 和 `domains/10-parallel-comm/` 的优化卡选择方法。 [Kernel 优化方法目录](references/kernel-optimization-catalog.md) 只作为跨卡索引，覆盖任务粒度、共享预处理、矩阵映射、流式状态、归约、选择性融合、Cube tile、pipeline、Vector lane、物理布局、cache、native primitive、数值等价、依赖、early dispatch、scratch、runtime capacity、分布式通信、Exact TopK、active work、resident input、compiler buffer 和 recurrent state 方法。

## 证据和退出条件

每个候选至少记录以下内容。

- 任务和 Blueprint commit，源码、环境、权重、设备和输入身份。
- 场景、诊断、选用方法、前置条件和不适用条件。
- 可证伪的瓶颈假设，预计节省的工作、字节、提交、等待或资源。
- 实际源码修改、编译结果、生成代码或 trace 证据。
- 受影响 case 的 correctness、状态、边界和资源回归。
- baseline/candidate 的原始样本、统计量、失败请求、覆盖范围和噪声。
- `adopted`、`rejected`、`rolled-back`、`not-applicable`、`inconclusive` 或 `unfinished` 决定及原因。

正确性失败、输入或状态不匹配、trace 丢失、统计口径改变、性能收益处于噪声范围或覆盖不足时，保留对应状态，不把它写成优化成功。候选不能修改 reference、输入、容差、验收门槛或统计定义来获得通过。

## 资源

- [服务优化方法目录](references/serving-optimization-catalog.md)
- [Kernel 优化方法目录](references/kernel-optimization-catalog.md)
- [Serving Benchmark 参考资料](references/serving-benchmark/README.md)
- [测量与 profiling 合同](references/measurement-and-profiling.md)
- [证据产物](references/artifacts.md)
- [服务生命周期](workflows/model-serving-lifecycle.md)
- [服务优化循环](workflows/optimization-cycle.md)
- [冻结与服务验收](workflows/baseline-acceptance.md)
- [分层精度验证](validation/layered-precision-verification.md)
- [反馈记录流程](feedback/agent-workflow.md)

`scripts/` 中的工具用于证据处理，不是性能验收本身。使用 [trace_recorder.py](scripts/trace_recorder.py)、[trace_tools.py](scripts/trace_tools.py) 和 [render_serving_strace.py](scripts/render_serving_strace.py) 时，保留原始输入和输出，并在正式 benchmark 中关闭诊断插桩。`compare_results.py` 只提供可复现 JSON 样本的描述性比较。
