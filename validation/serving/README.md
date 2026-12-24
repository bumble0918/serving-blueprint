# Generated Serving Validation

本目录验证自动生成的推理服务是否完整实现了 TASK_INPUT 要求的 serving 特性。它使用外部生成服务、外部模型、PyPTO runtime 和设备资源，不把这些实体资源写入 Blueprint。

## 验证层次

| 层次 | 内容 | 设备要求 |
| --- | --- | --- |
| static | manifest、启动命令、CLI 参数和 feature mapping | 不需要 |
| runtime | 服务启动、health、models、completion、SSE、metrics 和 shutdown | 需要目标 runtime |
| behavior | 必需特性的定向用例与包外证据 | 目标设备和 runtime |

## 入口

验证器从 `--manifest` 读取 `serving_manifest.yaml`。按独立交付白名单打包时，将 manifest 与验证报告保存在包外证据目录。启动 argv 中的相对路径以 `--service-root` 指定的服务目录为准。

~~~bash
python -m validation.serving.run_serving_validation \
  --spec "$TASK_INPUT" \
  --service-root "$DELIVERY_DIR" \
  --manifest "$EVIDENCE_DIR/serving_manifest.yaml" \
  --behavior-evidence "$EVIDENCE_DIR/serving-behavior.json" \
  --pypto-revision "$PYPTO_REVISION" \
  --output "$EVIDENCE_DIR/serving-validation.json"
~~~

验证结果使用 `passed`、`partial` 和 `failed`。缺少必需特性的定向证据时输出 `partial`，与输入冲突或探针失败时输出 `failed`。报告记录 `metadata.scope`，最终交付使用 `runtime` 报告。

验证 manifest 至少包含下列字段。独立交付包的 `service.command` 以 `./run.sh` 开头，附上实际启动参数。

~~~yaml
schema: 1
service:
  command: ["./run.sh"]
  host: 127.0.0.1
  port: 8000
  startup_timeout_seconds: 120
  shutdown_timeout_seconds: 30
  model_name: example-model
  endpoints:
    health: /health
    models: /v1/models
    chat_completions: /v1/chat/completions
    metrics: /metrics
  metrics_format: prometheus
  # For JSON metrics, set metrics_format: json and map semantic names to dot paths.
  # metrics_paths:
  #   prompt_tokens: counters.prompt_tokens
  #   generation_tokens: request_counters.output_tokens
  #   ttft: timing_ms.ttft_ms.p95
  #   tpot: timing_ms.tpot_ms.p95
  # metrics_types:
  #   prompt_tokens: counter
  #   generation_tokens: counter
  #   ttft: gauge
  #   tpot: gauge
features:
  supported: [http, sse]
~~~

service.command 是可执行的 argv 列表。./ 路径相对于生成服务目录，$ 加 {SERVICE_ROOT} 可用于显式引用该目录。features.supported 必须覆盖输入 YAML 的 required 集合，并且不能包含 disabled 集合。

对于 `pypto_serving_integrated` 目标，最小 `serving_manifest.yaml` 示例（直接指向目标仓启动命令，`--service-root` 传入 `$TARGET_REPO`）：

~~~yaml
schema: 1
service:
  command: ["python3", "-m", "<serving-entrypoint>", "--model", "/absolute/path/to/model-checkpoint"]
  host: 127.0.0.1
  port: 8000
  model_name: example-model
  endpoints: {health: /health, models: /v1/models, chat_completions: /v1/chat/completions, metrics: /metrics}
features:
  supported: [http, sse, ttft-tpot-observability]
~~~

## 启动参数

启用单进程 CLI 参数检查时（`schema: 1` 默认开启，`schema: 2` 需在 `target.check_cli_flags: true` 显式开启），验证器检查 `--help` 是否列出 `--max-num-batched-tokens`、`--max-num-seqs` 和 `--max-model-len`；仅当 `chunked-prefill` 属于必需特性时额外检查 `--long-prefill-token-threshold`。输入 YAML 中配置的部署参数会传给服务，manifest 中显式设置的调度参数及并行度必须与 spec 一致。多角色部署（如 1P1D / Router）默认跳过扁平 `--help` 参数检查，直接验证对外入口黑盒协议。

| 输入字段 | `--help` 中应列出的参数 | 启动 argv 兼容别名 |
| --- | --- | --- |
| `deployment.tp` | `--tensor-parallel-size` | `--tp` |
| `deployment.dp` | `--data-parallel-size` | `--dp` |
| `deployment.ep` | `--expert-parallel-size` | `--ep` |

配置了对应字段时才检查该并行参数，包括并行度为 `1` 的情况。并行度必须是正整数。验证器补齐启动命令中缺少的并行参数，保留值一致的长参数或别名。manifest 与输入 YAML 的值冲突时，报告 `cli.parallel_sizes` 失败并终止验证。

`--static-only` 执行 manifest 和 CLI 检查。完整验证以相同参数启动服务并进行请求探测。实际 rank 拓扑与并行执行还需通过目标环境中的设备证据核对。

## 检查范围

- 验证器启动服务，核对 health 和 models，验证普通 chat completion 的文本、结束原因和 usage，以及 SSE 的内容事件、结束原因与终止帧。
- metrics 检查命名的指标族和探测前后的 prompt token、生成 token、TTFT、TPOT 变化。
- `metrics_format` 需要和实际响应格式一致。Prometheus 文本格式使用 contract 中的指标族检查。JSON metrics 服务通过 manifest 的 `metrics_paths` 和 `metrics_types` 声明语义字段路径及类型。`prompt_tokens`、`generation_tokens` 必须是累计 counter，`ttft`、`tpot` 使用 gauge。路径、单位、累计边界和空值语义需要写入服务合同。
- 如果 JSON `/metrics` 没有累计接收 prompt token 计数器，不得把实际计算量或缓存跳过量映射为 `prompt_tokens`。应补充服务端累计 prompt counter，或将 Prefix Cache 行为证据作为独立验收项。
- 其余必需特性逐项提交真机用例，包含 `chat-template`、增量 detokenize、分页 KV、chunked prefill、并行执行、异步调度、prefix cache、Prefix Cache 命中率、Tool Calling 和启用的投机。运行事件可借助 `--profile-trace` 检索，报告标记为 `observed`。最终行为判定来自目标设备上的用例和原始证据。[模型孵化场景中的行为验证](../../scenarios/model-incubation/workflow.md)

Tool Calling 的行为证据至少包含普通响应、SSE 参数增量、assistant 工具调用到 `role=tool` 结果的续接、非法参数、截断调用和取消。Chat 输出预算作为独立特性验证 `chat_output_budget_context`，确认请求预算先做 context 检查、再裁剪到服务 cap。需要模型特定兼容策略时，应在模型特定文档或验证报告中声明并验证对应字段规范化、历史处理和计数器。`prefix-caching` 用于证明缓存启用后的请求正确性、命中和状态隔离；`prefix-cache-metrics` 额外用于证明 `cached_tokens`、命中率和实际 Prefill 工作量的指标口径，不能用单次热请求替代。协议适配证据需要记录客户端版本、请求 JSON、认证头、返回字段和终止事件。

`--behavior-evidence` 接受包外 JSON。`features` 的键使用 spec 中的特性名，每项写入实际判定、用例 ID 和原始证据路径及摘要。证据路径相对于该 JSON。制品身份与当前验收包一致。[制品身份](../delivery/README.md)

~~~json
{
  "identity": {"spec_sha256": "<hash>", "package_sha256": "<hash>", "pypto_revision": "<commit>"},
  "features": {
    "chunked-prefill": {
      "status": "passed", "case_id": "long-prompt-across-chunks",
      "artifacts": [{"path": "chunked-prefill.json", "sha256": "<hash>"}]
    },
    "tool-calling": {
      "status": "passed", "case_id": "qwen-tool-roundtrip",
      "cases": {
        "non_stream_tool_call": "passed",
        "stream_tool_call": "passed",
        "tool_result_continuation": "passed",
        "multi_round_tool_call": "passed",
        "multiple_tool_calls": "passed",
        "truncated_tool_call": "passed",
        "invalid_tool_output": "passed",
        "tool_execution_timeout": "passed",
        "cancellation_recovery": "passed",
        "post_tool_plain_request": "passed"
      },
      "artifacts": [{"path": "tool-calling.json", "sha256": "<hash>"}]
    }
  }
}
~~~

正式性能使用关闭插桩的 benchmark。[性能验证](../performance/README.md)
