---
id: "ref-serving-benchmark-trace"
kind: "reference"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-21"
owner_role: "serving-optimization-maintainers"
related: ["wf-serving-benchmark", "ref-aiperf-serving-benchmark", "ref-serving-benchmark-fixed", "val-serving-e2e"]
sources: ["https://github.com/SemiAnalysisAI/agentx-harness", "https://huggingface.co/datasets/semianalysisai/cc-traces-weka-062126", "https://inferencex.semianalysis.com/zh/agentx/methodology"]
tags: ["agentx", "trace", "closed-loop", "benchmark"]
---

# 阶段 3：AgentX 多轮轨迹测评

## 负载语义

AgentX 回放匿名化的 Agent 会话结构并生成合成请求，保留请求长度、共享前缀、轮间等待、主/子 Agent 关系和 SPAWN/JOIN 依赖，不保留原始 prompt、代码或工具结果。每一轮发送累积的消息历史，服务有机会复用前缀。

轨迹按会话树的依赖和轮间时间推进，属于 closed-loop 回放；上一轮或父请求未完成时，后续轮次不会被当成独立的 open-loop 请求提前发出。

它衡量推理服务承载编码 Agent 工作流时的延迟、吞吐、缓存和稳定性，不评价代码正确率或任务完成率。会话树并发与服务端 batch、有效设备并发是三个不同变量，报告中必须分开。

## 进入条件

- 固定模型、tokenizer、服务配置、数据集版本和随机 seed；
- 根据服务最大上下文设置 `--max-context-length`，明确过滤范围；
- 明确正式窗口、预热和结束排空，预热不混入正式结果；
- 在 [合同阶段](contract.md) 已确认 `pd-hybrid` 或 `pd-disaggregated`，并记录客户端与服务端的资源分母、P/D 拓扑和缓存策略；
- 已通过固定长度 smoke/normal，或在任务记录中明确为何跳过。

## 命令模板

```bash
"$AIPERF_BIN" profile \
  --scenario inferencex-agentx-mvp \
  --url "$AIPERF_URL" \
  --model "$AIPERF_MODEL" \
  --tokenizer "$AIPERF_TOKENIZER" \
  --endpoint-type chat \
  --public-dataset semianalysis_cc_traces_weka_062126 \
  --concurrency "$AGENTX_CONCURRENCY" \
  --use-server-token-count \
  --streaming \
  --extra-inputs ignore_eos:true \
  --cache-bust first_turn_prefix \
  --max-context-length "$MAX_CONTEXT_LENGTH" \
  --benchmark-duration "$AGENTX_DURATION" \
  --random-seed 20260707 \
  --artifact-dir "$AIPERF_OUT/agentx-c${AGENTX_CONCURRENCY}"
```

如果服务或 tokenizer 不支持某个参数，必须记录删除原因并在所有对照中保持一致。`--unsafe-override` 只能用于短时调试；带该选项或低于正式窗口的结果标为探索，不得用于验收。

## 并发矩阵

先根据任务目标冻结矩阵，再逐档执行并保留独立目录。可用以下范围设计起点：

| 测评目标 | 起点 | 需要同时观察 |
| --- | --- | --- |
| 高吞吐 | 64、128；容量允许时 256 | 输出吞吐、P90/P99 ITL、失败/取消、每芯片吞吐和资源峰值 |
| 低时延 | 1、2、4 | TTFT、P90/P99 ITL、请求完成时间、服务空闲和冷启动状态 |
| 全场景 | 1、2/4、64、128 | 各档独立结论，不能用一档平均值覆盖另一档 |

并发不是越高越好。高并发若造成拒绝、取消或超出资源合同，应作为容量/稳定性结果保留，而不是删除失败请求后继续比较。

## 三个基础场景的参数继承

固定长度阶段的三个基础场景直接继承本次 AgentX 轨迹测评的 concurrency。若轨迹测评使用 `concurrency=1`，三个基础场景也使用 `concurrency=1`；若使用 `concurrency=64`，三个基础场景也使用 `concurrency=64`。不能用固定的 64 替换任务合同中的轨迹 concurrency。

每个基础场景的正式 `request-count` 至少为 `concurrency × 2`。低负载或低时延场景的单请求完成较快，应使用更高倍数以获得足够样本，建议从 `concurrency × 8` 或更高开始；具体倍数、warmup 请求和正式样本数写入任务合同。正式请求数不包含 warmup，三个场景的正式请求倍数应保持一致，便于比较。

## 六个轨迹诊断维度

这些维度帮助解释轨迹差距，不代表官方独立子基准，也不要求每个任务全部执行：

1. S1 冷长输入 Prefill；
2. S2 热前缀加短增量；
3. S3 长上下文短/中回答；
4. S4 长回答尾部；
5. S5 混合并发与 KV 压力；
6. S6 子 Agent 扇出、等待与回收。

固定长度的三个基础场景只能近似 S1/S2/S3/S4 的部分负载；不能用独立请求模拟 S6，也不能凭 `--max-concurrency` 复现父子依赖。

## 轨迹阶段产物

每个并发档位保留：命令和退出状态、输入配置、数据集与 seed、预热边界、请求级结果、错误/取消/未完成清单、`submission_valid` 和无效原因、服务端运行 ID，以及原始日志和汇总。轨迹测评发现问题后，转到 [结果分析](analysis.md)；不要在本阶段直接加载全部优化卡。
