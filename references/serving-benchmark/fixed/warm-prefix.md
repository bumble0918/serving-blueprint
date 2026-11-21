---
id: "ref-serving-benchmark-warm-prefix"
kind: "reference"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-21"
owner_role: "serving-optimization-maintainers"
related: ["ref-serving-benchmark-fixed", "diag-serving-benchmark", "opt-prefix-state-budget", "opt-prefill-budget"]
sources: ["https://github.com/SemiAnalysisAI/agentx-harness"]
tags: ["fixed-length", "prefix-cache", "prefill"]
---

# 基础场景：热前缀加短增量

## 合同

用一条 warmup 请求建立人工共享前缀，正式请求只增加少量新 token，观察热前缀下的调度、准入和增量 Prefill。推荐两档为 `65,536 + 1,024` 和 `262,144 + 2,048`，输出上限 256，并发继承 AgentX 轨迹合同。

warmup 不计入正式结果。执行后必须核对正式请求的服务端 P 命中和实际需补算 token；理论前缀相同不等于服务端一定命中。

## 命令模板

以下变量应来自固定长度流程的公共准备，并且 `AGENTX_CONCURRENCY` 必须等于任务合同中计划的 AgentX 轨迹 concurrency：`AIPERF_BIN`、`AIPERF_URL`、`AIPERF_MODEL`、`AIPERF_TOKENIZER`、`AIPERF_OUT`、`AGENTX_CONCURRENCY`、`FIXED_REQUEST_COUNT`。

```bash
"$AIPERF_BIN" profile \
  --url "$AIPERF_URL" --model "$AIPERF_MODEL" \
  --tokenizer "$AIPERF_TOKENIZER" --endpoint-type chat --streaming \
  --prompt-corpus coding \
  --num-prefix-prompts 1 --prefix-prompt-length 65536 \
  --isl 1024 --isl-stddev 0 --osl 256 \
  --warmup-request-count 1 --num-warmup-sessions 1 \
  --num-prompts "$FIXED_REQUEST_COUNT" --request-count "$FIXED_REQUEST_COUNT" --concurrency "$AGENTX_CONCURRENCY" \
  --random-seed 20260707 --extra-inputs ignore_eos:true \
  --artifact-dir "$AIPERF_OUT/warm-prefix-66560"
```

第二档将前缀改为 `262144`、增量改为 `2048`、seed 改为 `20260708`、产物目录改为 `warm-prefix-264192`。消息模板会带来少量长度偏差，以实际 token 计数为准。

## 结果与归因边界

重点记录正式请求的 P 命中、P 需补算、TTFT 中位数/P90 和首个计划授权前等待。高理论命中但 TTFT 仍高时，先检查准入和调度等待；不能直接把完整上下文长度当成实际 Prefill 工作量。

正式请求数由 `FIXED_REQUEST_COUNT` 控制，必须继承 AgentX 轨迹 concurrency；warmup 请求不计入该数量。
