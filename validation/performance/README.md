# 性能验证

读取 `TASK_INPUT.workload` 和 `TASK_INPUT.performance`。固定请求矩阵、采样、prefix cache、warmup、重复次数、统计量、P/D 模式和资源分母。逐点检查 TTFT/TPOT，不能使用吞吐覆盖失败指标。

Serving Benchmark 的阶段资料位于 [`serving-benchmark/`](serving-benchmark/README.md)，包括合同预检、固定长度场景、AIPerf、AgentX 轨迹和结果分析。

## 性能结果验收

用在线客户端实际测量两侧服务，将结果整理为下面的 JSON。每个 `id / concurrency` 对应 spec 中一个性能点。每轮记录正式成功数、失败数、预热数和该轮的统计量。TTFT、TPOT 使用毫秒，输出吞吐使用 token/s。两侧使用同一份冻结负载记录的 `workload_sha256`，其中记录请求集、checkpoint、tokenizer、拓扑、客户端、采样和缓存条件。

~~~json
{
  "identity": {"spec_sha256": "<hash>", "package_sha256": "<hash>", "pypto_revision": "<commit>"},
  "engine": "vllm-ascend",
  "engine_version": "v0.30.0",
  "workload_sha256": "<hash>",
  "profiling_enabled": false,
  "cases": [
    {
      "id": "short", "concurrency": 1, "prompt_tokens": 128, "output_tokens": 128,
      "rounds": [
        {"successful_requests": 50, "failed_requests": 0, "warmup_requests": 10,
         "ttft": {"p50": 30, "p95": 40}, "tpot": {"p50": 5, "p95": 8},
         "output_tokens_per_s": 100}
      ]
    }
  ]
}
~~~

示例展示一个负载点的一轮。提交时填满 spec 指定的矩阵和轮数。基线的 `identity` 填写 spec 摘要，候选的 `identity` 还需包含生产包摘要和实际 PyPTO 版本。[制品身份](../delivery/README.md)

~~~bash
python -m validation.performance.compare_performance \
  "$EVIDENCE_DIR/baseline.json" "$EVIDENCE_DIR/candidate.json" --spec "$TASK_INPUT" \
  > "$EVIDENCE_DIR/performance.json"
python -m validation.performance.run_benchmark "$EVIDENCE_DIR/performance.json" --spec "$TASK_INPUT"
~~~

验收对每点每项统计量取多轮中位数，逐项计算候选与基线比值，并检查 spec 中配置的候选 SLO。保存客户端原始结果和运行条件以便复算。
