---
id: "ref-serving-benchmark-decode-boundaries"
kind: "reference"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-21"
owner_role: "serving-optimization-maintainers"
related: ["ref-serving-benchmark-fixed", "diag-serving-benchmark", "diag-decode-idle", "opt-host-device-overlap"]
sources: ["https://github.com/SemiAnalysisAI/agentx-harness"]
tags: ["fixed-length", "decode", "tail-latency"]
---

# 基础场景：短输出收尾与长输出稳定 Decode

## 短输出收尾

输入 32,768 和 131,072，输出上限 128，并发继承 AgentX 轨迹合同。示例：

以下变量应来自固定长度流程的公共准备：`AIPERF_BIN`、`AIPERF_URL`、`AIPERF_MODEL`、`AIPERF_TOKENIZER`、`AIPERF_OUT`、`AGENTX_CONCURRENCY`、`FIXED_REQUEST_COUNT`。

```bash
"$AIPERF_BIN" profile \
  --url "$AIPERF_URL" --model "$AIPERF_MODEL" \
  --tokenizer "$AIPERF_TOKENIZER" --endpoint-type chat --streaming \
  --prompt-corpus coding --isl 32768 --isl-stddev 0 --osl 128 \
  --num-prompts "$FIXED_REQUEST_COUNT" --request-count "$FIXED_REQUEST_COUNT" --concurrency "$AGENTX_CONCURRENCY" \
  --random-seed 20410001 --extra-inputs ignore_eos:true \
  --artifact-dir "$AIPERF_OUT/decode-short-32768"
```

再次执行时将输入、seed 和目录替换为 `131072`、`20410002` 和 `decode-short-131072`。

## 长输出稳定 Decode

保留同样的两个输入长度，输出上限改为 4,096，目录和 seed 使用 `decode-long-32768`/`20420001` 与 `decode-long-131072`/`20420002`。命令仅需把短输出模板中的 `--osl 128`、seed 和目录替换为对应值，并继续使用 `FIXED_REQUEST_COUNT` 与 `AGENTX_CONCURRENCY`。

## 结果与归因边界

短输出记录请求 ITL、最后一个流间隔、请求总时延，以及客户端 Decode 时段与服务端 Decode 引擎耗时的差值。长输出还要记录实际输出长度、Decode 总时长、稳定阶段 ITL/TPOT、输出吞吐和成功率。

短输出中固定结束、回收或结果发布等待会被少量 token 放大；长输出才更适合观察稳定 Decode。客户端 Decode 时段包含调度、传输和收尾，不是内核步时。若要隔离结束路径，可追加并发 1 的辅助组，但必须另标为辅助实验。

本基础场景的 concurrency 必须继承 AgentX 轨迹测评值，正式请求数至少为 concurrency 的两倍；低负载场景采用更高倍数。
