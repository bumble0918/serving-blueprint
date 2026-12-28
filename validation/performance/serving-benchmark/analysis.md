---
id: "ref-serving-benchmark-analysis"
kind: "reference"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-21"
owner_role: "serving-optimization-maintainers"
related: ["diag-serving-benchmark", "diag-pypto-serving-profiling", "wf-serving-benchmark"]
sources: ["https://github.com/SemiAnalysisAI/agentx-harness", "https://inferencex.semianalysis.com/zh/agentx/methodology"]
tags: ["benchmark", "analysis", "metrics", "profiling"]
---

# 阶段 4：结果分析与瓶颈定位

本阶段把客户端产物、服务端请求日志和 Host/device trace 对齐，形成带反证的瓶颈假设。Profile 用来提出假设，干净的无插桩运行用来验证成绩；插桩本身可能改变异步和吞吐。

## 第一遍：有效性和分母

先按请求保留原始表，再计算汇总：

- 总请求、成功、HTTP 错误、拒绝、取消、窗口结束未完成；
- 实际输入/输出 token，是否自然 EOS，是否达到 OSL；
- `submission_valid` 及无效原因；
- 客户端 concurrency、服务端 active/ready/effective batch、每 rank 和每芯片资源；
- 冷/热缓存、理论前缀命中、服务端实际 P/D 命中（若有）；
- 预热、正式窗口、grace/排空和关闭阶段边界。

只看成功请求平均值会丢掉排队最久和最终取消的请求；只用完整输入 token 也不能代表 Prefill 实际补算量。

## 客户端指标口径

对成功流式请求，令 `t0` 为发起时间，`t1/t2` 为第一/第二个非空流块到达时间，`L` 为总请求时延，`O` 为实际输出 token 数：

| 指标 | 口径 | 使用条件 |
| --- | --- | --- |
| TTFT | `t1 - t0` | 包含排队、网络、Prefill 和首块发布 |
| TTST | `t2 - t1` | 前两个非空块之间，不是到第二块的总时间 |
| ITL | `(L - TTFT) / (O - 1)` | 仅 `O >= 2`；短输出容易被收尾等待放大 |
| Output Token Throughput Per User | `1 / ITL` | 以秒为单位，不含 TTFT |
| E2E Output Token Throughput | `O / L` | 包含 TTFT，不能当系统总吞吐 |
| P90 Interactivity | `1000 / P90(ITL_ms)` | 用于与每芯片输出吞吐画目标图时，单位需保持一致 |
| Output Token Throughput per Chip | `Output Token Throughput / chip_count` | 芯片数必须来自同一资源合同 |

按请求等权平均和按 token 加权平均回答不同问题，不能互相替代。P50/P90/P99、均值和原始样本数应同时记录。

## 第二遍：服务端时间线

若 TTFT 或 ITL 异常，至少关联以下事件：`route`、ready/prepare、首次计划授权、submit、device start/end、P/D 阶段切换或传输、首 chunk、结果发布、采样、reclaim、retire。统一 monotonic 时钟，跨进程和 rank 保留 request/dispatch/epoch 关联。

## 按 P/D 部署模式分流

先读取合同中的 `deployment_mode`，再选择时间线和资源分母：

| 模式 | 应重点核对 | 不应直接套用 |
| --- | --- | --- |
| `pd-hybrid` | 同一资源池中 Prefill/Decode 的准入和批处理、阶段切换、共享 KV/内存、Host 准备、设备空洞和有效 batch | 分离部署的 handoff 传输时延、链路带宽和跨池平衡结论 |
| `pd-disaggregated` | Prefill 与 Decode 各自排队和完成、handoff/状态传输、链路带宽与错误、两侧容量和副本利用率、状态恢复 | 混合部署的同池争用结论，或把 P/D 两侧时间简单相加 |

混合部署可以没有独立的 P/D 网络传输事件；分离部署必须保留传输开始/结束、状态字节和两侧 request/epoch 关联。两种模式分别建立 baseline，不能只用总输出吞吐计算跨模式倍率。

优先回答：

1. 请求是否在进入设备前长期排队；
2. Prefill 命中高但新增 token 是否仍等待准入；
3. 是否有大量在途请求而 Decode commit 稀少；
4. 短输出是否被固定结束、状态回收或发布等待放大；
5. P/D 一侧命中而另一侧 miss 时，状态恢复或传输是否重算；
6. 某 rank、通信或设备关键路径是否独占完成时间。

日志不完整时把区间记为 `unknown`，不能用 Host wall 减 Device wall 或所有泳道求和直接归因。

## 第三遍：按症状分流

| 症状 | 先验证 | 可能下一入口 |
| --- | --- | --- |
| TTFT 高、首个计划授权前占比高 | 准入、排队、Prefill budget、P/D 传输和缓存命中 | [症状路由树](../../../methodology/diagnostics/symptom-routing-tree.md)、准入排队与 Prefill 分块检查 |
| 在途请求多但 Decode commit/有效 B 低 | ready 供给、状态维护、Host 准备、结果发布和调度 | [症状路由树](../../../methodology/diagnostics/symptom-routing-tree.md)、[异步下发不变量](../../../methodology/hardware-invariants/pypto-simpler-runtime.md) |
| 短输出 ITL 高、最后流间隔异常 | 结束、回收、采样和客户端发布边界 | [症状路由树](../../../methodology/diagnostics/symptom-routing-tree.md)、[增量输出与尾延迟模式](../../../methodology/serving-patterns/pypto-serving-patterns.md) |
| 理论 prefix hit 高、服务实际命中低 | cache bust、块边界、P/D 状态和容量淘汰 | [症状路由树](../../../methodology/diagnostics/symptom-routing-tree.md)、前缀语义与 KV 淘汰检查 |
| 多 rank 时间或失败不一致 | rank trace、通信、拓扑和错误传播 | [通信与容量手册](../../../methodology/kernel-playbook/06-dependencies-capacity-and-comm.md) |
| 成功率随并发下降 | 容量、限流、超时、错误和取消分母 | [症状路由树](../../../methodology/diagnostics/symptom-routing-tree.md)、准入上限与内存分解检查 |

优化卡只在症状证据和前置条件满足后加载。每个候选都记录预期改变的事件、反例、正确性风险和回滚条件。

## 分析产物

```text
request-events.csv       # 成功、错误、取消和未完成均保留
metric-summary.json      # 指标、分位数、样本数和分母
timeline/                # 服务端/Host/device 对齐片段
hypotheses.md            # 观察、归因、反证、置信度和下一项探测
```

局部 Host/device 时间下降后，必须关闭诊断插桩，在同一合同下重新测量端到端 TTFT、ITL、吞吐、资源和成功率。
