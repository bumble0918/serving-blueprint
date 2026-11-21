---
id: "val-serving-e2e"
kind: "validation"
status: "complete"
evidence_level: "source-reviewed"
related: ["wf-pypto-optimization", "wf-serving-benchmark", "diag-pypto-serving-profiling", "diag-serving-benchmark", "scn-serving-optimization"]
tags: ["serving", "benchmark", "ttft", "tpot", "accuracy", "delivery"]
---

# Serving 端到端验收

验证顺序由任务合同决定，通常包括环境和源码身份、状态/短生成、vLLM-Ascend 或指定 baseline、正式 TTFT/TPOT/throughput、数据集准确率、独立部署和资源清理。

双方冻结相同 checkpoint、请求矩阵、sampling、SSE、prefix policy、warmup、请求数、重复次数、统计量、拓扑和资源。验证普通/SSE、batch、mixed P/D、chunk、prefix、取消、speculative、状态隔离、错误和停止清理。

Host profile、device timing、kernel/PMU 和 dataset score 分别记录。局部 operator 加速需要回到完整 serving 请求重新测量，不能直接写成 TTFT/TPOT 收益。

## Serving 性能测评验收

Serving benchmark 还必须冻结并记录：

- `pd-hybrid` 或 `pd-disaggregated` 部署模式、P/D 资源池、拓扑和芯片数分母；
- 模型、权重、tokenizer、源码/镜像、PyPTO/runtime/CANN/Torch、AIPerf/AgentX 和数据集版本；
- 用户提供的目标值，或同模型 vLLM-Ascend reference 的版本、硬件、量化、输入长度、输出上限、目标执行 batch、sampling、streaming、warmup、重复次数和统计口径；
- 输入/输出分布、目标执行 batch、客户端 concurrency、服务端 observed effective batch、EOS、SSE、到达模式、AgentX concurrency、warmup、正式窗口、seed 和重复次数；
- 成功、HTTP 错误、拒绝、取消、超时和窗口结束未完成请求；
- 实际 token 数、缓存冷热、理论前缀命中和服务端实际 KV/P/D 命中（若可用）。

P/D 混合部署的验收应覆盖同一资源池中的 Prefill/Decode 竞争、阶段切换和有效 batch；P/D 分离部署还应覆盖两侧队列、handoff/状态传输、链路和容量平衡。两种模式分别建立 baseline，不能合并倍率。

阶段 2 的默认晋级顺序为：输入 128/256/512/1,024、输出 64、concurrency 1；输入 256/512/1,024、输出 128、concurrency 4；输入 8,192、输出 1,024、concurrency 16；输入 32,768、输出 1,024、concurrency 32。用户合同可以替换这些默认项，但每个档位都必须有事前目标或可比 reference。

客户端指标按统一口径计算：

| 指标 | 口径 |
| --- | --- |
| TTFT | 首个非空流块到达时间减请求发起时间 |
| TTST | 第二个非空流块与第一个非空流块的时间间隔 |
| ITL | `(request_latency - TTFT) / (output_tokens - 1)`，要求输出至少 2 token |
| E2E output throughput | `output_tokens / request_latency` |
| P90 interactivity | `1000 / P90(ITL_ms)` |
| output throughput per chip | 输出吞吐除以同一合同的芯片数 |

正式通过要求同时满足 correctness、有效性、性能、资源和复现门禁。只看成功请求平均值、只看理论缓存命中、使用诊断插桩成绩或用固定长度代理替代 AgentX 会话树，均不能作为正式通过证据。详细阶段资料见 [Serving Benchmark 参考资料](../references/serving-benchmark/README.md)。
