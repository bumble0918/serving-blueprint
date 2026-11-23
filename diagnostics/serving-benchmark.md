---
id: "diag-serving-benchmark"
kind: "diagnostic"
status: "complete"
evidence_level: "source-reviewed"
related: ["scn-serving-optimization", "diag-pypto-serving-profiling", "val-serving-e2e"]
tags: ["benchmark", "vllm", "aisbench", "ttft", "tpot"]
---

# Serving Benchmark 与评测诊断

## 进入条件

需要建立 vLLM-Ascend 或其他 endpoint baseline、解释 TTFT/TPOT/throughput 差异、运行 AISBench，或诊断 benchmark 完成但结果无效。

## 先冻结合同

记录 checkpoint、tokenizer、served model ID、client/server 版本、endpoint、prompt/output 长度、请求数、warmup、重复、arrival/concurrency、sampling、SSE、prefix、topology、统计量和成功判定。baseline 与 candidate 使用相同请求集合和资源。

## vLLM benchmark

`vllm bench serve` 是 endpoint client，适合测 TTFT、TPOT、ITL、request throughput、output token throughput 和 total token throughput。`throughput`、`latency` 启动离线 engine，单独标记其测量对象。`random` dataset 用于控制 token 长度，有限 request rate 用于到达率实验，`inf` 用于最大吞吐压力。

保存成功/失败数、实际 token 数、p50/p99、warmup、详细结果、timeline 和客户端 revision。诊断 profile 不进入正式 benchmark。

## AISBench

先验证真实 `/v1/models` 和 `/v1/chat/completions`。冻结 dataset revision、split、template、few-shot、generation kwargs、thinking mode、max output、retry、subject/sample IDs、评分器和阈值。评测后检查 predictions、valid denominator、raw gold/prediction、truncation、连接错误和 summary。

全量数据、固定子集、短生成和性能各自回答不同问题。空 summary、全是短横线、0 分、只完成部分请求时，分别诊断服务、答案提取、评分配置和输出质量。

## 退出条件

只有 metric 边界、请求成功、统计量、错误、数据集分母和软件身份都完整，benchmark 才能进入候选决定。单次计时、健康检查或客户端进程启动不能作为通过证据。
