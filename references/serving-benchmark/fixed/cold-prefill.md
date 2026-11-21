---
id: "ref-serving-benchmark-cold-prefill"
kind: "reference"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-21"
owner_role: "serving-optimization-maintainers"
related: ["ref-serving-benchmark-fixed", "diag-serving-benchmark", "opt-prefill-budget", "opt-cost-admission"]
sources: ["https://github.com/SemiAnalysisAI/agentx-harness"]
tags: ["fixed-length", "prefill", "cold-cache"]
---

# 基础场景：冷长 Prefill

## 合同

并发突发长输入、输出上限 1 token，观察冷缓存下的 Prefill 排队和首 token 等待。推荐输入档位为 131,072 和 524,288；正式值、并发和请求数由任务合同冻结。

运行前必须清空或重启服务端 prefix/KV cache，并从服务端日志核对实际命中量。仅关闭客户端前缀池不能证明服务端没有历史缓存。

## 命令模板

以下变量应来自固定长度流程的公共准备，并且 `AGENTX_CONCURRENCY` 必须等于任务合同中计划的 AgentX 轨迹 concurrency：`AIPERF_BIN`、`AIPERF_URL`、`AIPERF_MODEL`、`AIPERF_TOKENIZER`、`AIPERF_OUT`、`AGENTX_CONCURRENCY`、`FIXED_REQUEST_COUNT`。

```bash
"$AIPERF_BIN" profile \
  --url "$AIPERF_URL" --model "$AIPERF_MODEL" \
  --tokenizer "$AIPERF_TOKENIZER" --endpoint-type chat --streaming \
  --prompt-corpus coding --isl 131072 --isl-stddev 0 --osl 1 \
  --num-prompts "$FIXED_REQUEST_COUNT" --request-count "$FIXED_REQUEST_COUNT" --concurrency "$AGENTX_CONCURRENCY" \
  --random-seed 20391779 --extra-inputs ignore_eos:true \
  --artifact-dir "$AIPERF_OUT/cold-prefill-131072"
```

将 `131072`、seed 和目录成组替换为 `524288`、`20391780` 和 `cold-prefill-524288`，再单独执行。不要把两个输入长度合并成一个均值。

`AGENTX_CONCURRENCY` 必须取自本次 AgentX 轨迹合同；正式请求数由 `FIXED_REQUEST_COUNT` 计算，至少为该 concurrency 的两倍，低负载时使用更高倍数。

## 结果与归因边界

记录 TTFT 中位数/P90、成功率、输入 token 吞吐、实际前缀命中，以及首个计划授权前的等待。输出只有 1 token 时，端到端时延主要用于观察 Prefill/准入，不足以评价稳定 Decode；不能用短输出的客户端 ITL 反推设备步时。
