---
id: "diag-serving-benchmark"
kind: "diagnostic"
status: "complete"
evidence_level: "source-reviewed"
related: ["scn-serving-optimization", "wf-serving-benchmark", "diag-pypto-serving-profiling", "val-serving-e2e"]
tags: ["benchmark", "vllm", "aisbench", "agentx", "ttft", "tpot"]
---

# Serving Benchmark 与评测诊断

## 进入条件

需要建立 vLLM-Ascend 或其他 endpoint baseline、使用 AIPerf/AgentX、解释 TTFT/TPOT/throughput 差异、运行 AISBench，或诊断 benchmark 完成但结果无效。

## 先冻结合同

记录 checkpoint、tokenizer、served model ID、client/server 版本、endpoint、P/D 部署模式、P/D 资源池和拓扑、prompt/output 长度、目标执行 batch、客户端 concurrency、实际 effective batch、请求数、warmup、重复、arrival、sampling、SSE、prefix、topology、统计量和成功判定。baseline 与 candidate 使用相同请求集合和资源。

P/D 模式必须在测评前确认：`pd-hybrid` 重点分析同一资源池中的 Prefill/Decode 竞争、连续批处理和阶段切换；`pd-disaggregated` 还要分析两侧队列、handoff/状态传输、链路带宽、状态恢复和容量平衡。两种模式分别建立基线，不能直接合并性能倍率。

## vLLM benchmark

`vllm bench serve` 是 endpoint client，适合测 TTFT、TPOT、ITL、request throughput、output token throughput 和 total token throughput。`throughput`、`latency` 启动离线 engine，单独标记其测量对象。`random` dataset 用于控制 token 长度，有限 request rate 用于到达率实验，`inf` 用于最大吞吐压力。

保存成功/失败数、实际 token 数、p50/p99、warmup、详细结果、timeline 和客户端 revision。诊断 profile 不进入正式 benchmark。

## AISBench

先验证真实 `/v1/models` 和 `/v1/chat/completions`。冻结 dataset revision、split、template、few-shot、generation kwargs、thinking mode、max output、retry、subject/sample IDs、评分器和阈值。评测后检查 predictions、valid denominator、raw gold/prediction、truncation、连接错误和 summary。

全量数据、固定子集、短生成和性能各自回答不同问题。空 summary、全是短横线、0 分、只完成部分请求时，分别诊断服务、答案提取、评分配置和输出质量。

## AIPerf 与 AgentX

普通 AIPerf `profile` 用于固定输入/输出长度的开发验证；AgentX 模式回放固定版本的多轮会话树，保留长上下文、共享前缀、轮间等待和父子 Agent 依赖。会话树 concurrency 不等于服务端 batch 或设备有效并发。

固定长度阶段拆分为三个基础场景：冷长 Prefill、热前缀加短增量、短输出收尾与长输出稳定 Decode。它们只用于隔离假设，必须继承 AgentX 任务合同中的 concurrency；正式请求数至少为 `concurrency × 2`，低负载或低时延场景使用更高倍数。详细命令和阶段资料见 [Serving Benchmark 参考资料](../references/serving-benchmark/README.md)。

固定长度开发验证在基础场景前先执行四档初期 concurrency=1 扫描（输入 128/256/512/1,024，输出 64），再执行三档初期 concurrency=4 扫描（输入 256/512/1,024，输出 128），之后才进入默认低负载和普通负载。用户提供的输入、输出、concurrency 或性能目标优先于默认矩阵。

结果分析先检查 `submission_valid`、成功/错误/取消/未完成、实际输入输出 token、缓存冷热和资源分母。理论前缀命中率不是服务端实际 KV 命中率；缺少服务端时间线时只能给出客户端可见结论。

## 症状分流

| 症状 | 首要证据 | 下一步 |
| --- | --- | --- |
| TTFT 高、首个计划授权前等待长 | route、ready、准入、Prefill 资源和 P/D 事件 | 读取 `references/serving-benchmark/analysis.md`，再进入调度或容量诊断 |
| 在途请求多、Decode 供给少 | active/ready/effective batch、状态维护、Host prepare、commit/finish | 进入 `diagnostics/decode-idle.md` 和端到端 profiling |
| 短输出 ITL 高、最后流块等待长 | EOS、sampling、reclaim、结果发布和客户端排空 | 区分收尾等待与稳定 Decode 步时 |
| 理论前缀命中高、实际命中低 | cache bust、块边界、P/D 状态和容量淘汰 | 进入 prefix/state 诊断 |
| 并发升高后错误或取消增加 | 每请求错误、拒绝、超时、资源高水位和有效分母 | 进入容量与准入诊断 |

## 退出条件

只有 metric 边界、请求成功、统计量、错误、数据集分母、P/D 模式和软件身份都完整，benchmark 才能进入候选决定。单次计时、健康检查或客户端进程启动不能作为通过证据。正式验收规则见 [Serving 端到端验收](../validation/serving-e2e.md)。
