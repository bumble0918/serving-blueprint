---
id: "wf-serving-benchmark"
kind: "workflow"
status: "complete"
evidence_level: "source-reviewed"
related: ["scn-serving-optimization", "diag-serving-benchmark", "val-serving-e2e"]
tags: ["benchmark", "serving", "agentx", "aiperf"]
---

# Serving Benchmark 工作流

本工作流组织 Serving 性能测评的阶段顺序。场景入口使用已有的 [Serving 优化场景](../scenarios/serving-optimization/README.md)，诊断使用 [Serving Benchmark 诊断](../diagnostics/serving-benchmark.md)，详细工具和阶段方法按需读取 [Serving Benchmark 参考资料](../references/serving-benchmark/README.md)。

```text
冻结合同和 P/D 模式
  → 服务与工具预检
  → 固定长度开发验证
  → AgentX 多轮轨迹
  → 指标和跨层证据分析
  → 基础场景归因/优化
  → 轨迹复测
  → 端到端验收和反馈
```

## 阶段门禁

| 阶段 | 读取 | 产物和门禁 |
| --- | --- | --- |
| 1. 合同与预检 | [contract](../references/serving-benchmark/contract.md)、[AIPerf](../references/serving-benchmark/aiperf.md) | 冻结模型、服务、P/D 模式、资源、负载、目标和 artifact；模式未确认时停止正式测评 |
| 2. 固定长度 | [fixed-profile](../references/serving-benchmark/fixed-profile.md) 及一个 `fixed/` 场景 | 先执行初期 concurrency=1/4 扫描，再执行低负载和普通负载；每档核对 concurrency、性能目标和有效性 |
| 3. AgentX 轨迹 | [agentx-trace](../references/serving-benchmark/agentx-trace.md) | 固定数据集、seed、并发档位、窗口和会话树结果 |
| 4. 结果分析 | [benchmark 诊断](../diagnostics/serving-benchmark.md)、[analysis](../references/serving-benchmark/analysis.md) | 请求级有效性、指标分母、服务时间线、假设、反证和下一项测量 |
| 5. 验收与反馈 | [Serving 端到端验收](../validation/serving-e2e.md)、[基线验收](baseline-acceptance.md)、[反馈流程](../feedback/agent-workflow.md) | 同合同 clean benchmark、正确性、资源、复现、决定和反馈记录 |

## 两级测评

五个阶段是本工作流的执行门禁，不是额外的目录层级。固定长度阶段先按初期 concurrency=1 → 初期 concurrency=4 → 低负载 → 普通负载的顺序验证接口、流式事件、基本 Prefill/Decode、concurrency 和性能目标，再进入 AgentX 轨迹。三个基础场景为冷长 Prefill、热前缀加短增量、短输出收尾与长输出稳定 Decode；它们是隔离瓶颈的代理，不是 AgentX 工作流成绩。

AgentX 的 concurrency 表示同时活跃的会话树。三个基础场景必须继承该值，不能固定使用某个并发数。每个基础场景正式请求数至少为 `concurrency × 2`；低负载或低时延场景使用更高倍数，建议从 `concurrency × 8` 起步，warmup 不计入正式样本。

高吞吐、低时延和全场景只用于设计并发矩阵的起点，最终值由服务容量、SLO 和资源预算冻结。不同 P/D 部署模式分别建立 baseline，不能直接合并吞吐倍率。

## 结果原则

先确认 `submission_valid`、成功/错误/取消/未完成、实际 token、缓存状态和资源条件，再比较 TTFT、ITL、吞吐和 goodput。理论前缀命中率不等于服务端实际 KV 命中率；客户端时间不能单独证明 Prefill、Decode 或设备 Kernel 的精确归因。

Profile 和 trace 用来提出假设，正式 benchmark 必须关闭诊断插桩。性能局部改善后，回到相同请求、状态、资源和统计合同做 clean A/B，再决定采用、拒绝、回滚或保留未决。
