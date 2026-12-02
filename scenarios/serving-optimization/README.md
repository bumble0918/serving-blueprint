# Serving 优化

本场景用于改善已有 PyPTO Serving 的 TTFT、TPOT、ITL、吞吐、goodput、容量、稳定性或资源成本。Agent 先复现并冻结服务 baseline，再用端到端证据定位瓶颈，实施隔离候选，最后用关闭诊断插桩的 clean A/B 判断结果。

- 任务输入模板：[input_spec.yaml](input_spec.yaml)
- 任务目标与约束：[goal.md](goal.md)
- 具体执行步骤：[Serving 优化工作流](workflow.md)

## 进入条件

进入前准备：

- `TASK_INPUT` 中的模型、权重、runtime、设备拓扑、请求矩阵和验收合同
- 当前服务源码和启动入口
- PyPTO、Simpler、PTOAS、pto-isa、CANN 和 vLLM-Ascend 的实际版本
- 当前服务的普通请求、SSE、状态、batch、cache、停止和资源回收结果
- 需要改善的指标、现象和已有证据

`task.mode: optimize` 适用于已有服务优化。模型生成场景已经产出并通过功能准入的服务时，从该服务进入本场景。

## 优化链路

```text
复现服务 baseline
→ 建立 vLLM-Ascend 对照
→ Serving 特性回归
→ bounded profile
→ 瓶颈假设
→ 选择 serving 或 kernel 机制
→ 隔离候选
→ correctness/state/capacity 回归
→ clean A/B
→ 接受、拒绝、回滚或记录未决
```

baseline 和 candidate 使用同一模型、权重、请求、状态、设备、统计量和验收门槛。候选修改冻结输入、reference、容差和指标定义，每轮只改变一个机制。

## 证据链

性能差距出现时，先读取 [Serving Profile 设计](../../domains/pypto-serving-design/profile/README.md)、[PyPTO Serving profiling 诊断](../../diagnostics/pypto-serving-profiling.md) 和 [端到端 trace 诊断](../../diagnostics/e2e-trace.md)。采集：

- request、scheduler、worker、runtime、sampling、output 和 reclaim span
- 每个实际 rank 的 Simpler Host STRACE
- request → batch → invocation → rank/device/task 关联
- profile window、warmup、请求合同和版本身份
- capture loss、flush、关闭状态和原始片段

profile 用于形成瓶颈假设。正式 TTFT、TPOT、ITL 和吞吐来自关闭诊断插桩后的 clean benchmark。

## 症状路由

| 症状 | 先读诊断 | 常用设计或实现 |
| --- | --- | --- |
| decode 间隙 | `diagnostics/decode-idle.md`、`diagnostics/pypto-serving-profiling.md` | [异步下发](../../domains/pypto-serving-design/runtime/async-dispatch.md)、连续批处理 |
| 长短请求混合和 chunk | `diagnostics/mixed-prefill.md` | [chunked prefill](../../domains/serving-system-design/serving/chunked-prefill.md)、动态 shape |
| batch churn 和大状态 | `diagnostics/state-maintenance.md`、`diagnostics/accuracy-state.md` | ModelRunner、KV cache、状态 ABI |
| prefix cache 成本 | `diagnostics/prefix-cost.md`、`diagnostics/state-maintenance.md` | prefix cache、KV 生命周期和状态复用 |
| 多卡和通信 | `diagnostics/comm-stall.md`、`diagnostics/pypto-serving-profiling.md` | TP、DP、EP、DistributedWorker |
| device operator 热点 | `diagnostics/kernel-bottleneck.md` | [PyPTO Kernel 优化技能](../../skills/opt-pypto-kernel/SKILL.md) |
| 编译、容量和依赖 | `diagnostics/compile-runtime.md` | 编译装载、动态 shape、runtime capacity |
| benchmark 或准确率异常 | `diagnostics/serving-benchmark.md` | vLLM benchmark、AISBench、性能和准确率验证 |

先证明瓶颈属于请求、Host、runtime、通信、device 或 kernel 层，再选择对应机制。Serving trace 和设备证据共同指向算子时，进入 [PyPTO Kernel 优化技能](../../skills/opt-pypto-kernel/SKILL.md)。局部 kernel 收益需要回到完整 serving 请求合同重新测量。

## 验证方式

候选修改后运行受影响的：

- 模型前向和短生成
- 状态续接、取消、EOS、slot 复用和失败回收
- TP、DP、EP 和实际 rank 执行
- chunked prefill、连续批处理、prefix cache 和异步下发
- capacity、failure 和服务生命周期
- `validation/serving/` 的 manifest、CLI、API、metrics 和 profile 检查

候选通过定向回归后，关闭 profiling 和 STRACE，按原始请求合同执行 clean A/B。逐点比较必需 TTFT、TPOT 和输入指定的其他指标。完整数据集准确率在性能达标后直接执行。

正式 Serving benchmark 依次读取[合同和预检](../../validation/performance/serving-benchmark/contract.md)、固定长度场景、AgentX 或任务指定轨迹和结果分析。固定长度场景用于隔离假设，正式结论回到同一份服务合同。

## 尝试记录

每次尝试在 `feedback/` 记录：

- Blueprint commit、Task input hash、源码、权重和 runtime 身份
- baseline 和 candidate 的启动命令、设备和请求合同
- 瓶颈假设、profile 窗口和关联证据
- 修改文件、使用的领域卡或 skill
- correctness、state、capacity、failure 和 clean A/B 结果
- 性能、资源、代价以及接受、拒绝、回滚或未决原因

证据不足时记录 `inconclusive` 或 `unfinished`。
