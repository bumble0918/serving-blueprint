---
id: "ref-serving-benchmark-fixed"
kind: "reference"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-21"
owner_role: "serving-optimization-maintainers"
related: ["wf-serving-benchmark", "ref-serving-benchmark-trace", "diag-serving-benchmark"]
sources: ["https://github.com/SemiAnalysisAI/agentx-harness"]
tags: ["benchmark", "fixed-length", "development"]
---

# 阶段 2：固定长度开发验证

固定长度测评用于低成本确认服务基本可用、指标采集正常，并为 AgentX 轨迹中的瓶颈准备隔离代理。它不是最终的 AgentX 工作流成绩。三个基础场景的 concurrency 必须等于任务合同中计划的 AgentX 轨迹 concurrency。

## 公共准备

```bash
export AIPERF_BIN=/path/to/agentx-harness/.venv/bin/aiperf
export AIPERF_URL=http://localhost:8000
export AIPERF_MODEL=YOUR_SERVED_MODEL
export AIPERF_TOKENIZER=/path/to/tokenizer
export AIPERF_OUT=/path/to/artifacts/fixed
mkdir -p "$AIPERF_OUT"

# 从本次 AgentX 轨迹合同继承，不要在这里另设固定并发；即使轨迹尚未执行，也要先冻结计划值。
: "${AGENTX_CONCURRENCY:?set AGENTX_CONCURRENCY from the AgentX trace contract}"
# 正式请求数至少为 concurrency×2；低负载/低时延建议使用 8 或更高。
export FIXED_REQUEST_MULTIPLIER=${FIXED_REQUEST_MULTIPLIER:-8}
export FIXED_REQUEST_COUNT=$((AGENTX_CONCURRENCY * FIXED_REQUEST_MULTIPLIER))
```

所有场景默认使用 `chat`、streaming、固定输入长度和独立 artifact 目录。服务不接受 `ignore_eos` 时删除该参数，并用实际输出 token 统计 ITL 和吞吐。

## 测试合同与默认矩阵

阶段 2 先执行初期固定长度开发验证，再执行低负载和普通负载验证。用户可以在合同中替换任意输入长度、输出上限、concurrency、请求数和性能目标；没有替换时使用下表默认项。

| 测试门 | 输入长度 | 输出上限 | concurrency | 默认正式请求数 | 晋级条件 |
| --- | ---: | ---: | ---: | ---: | --- |
| 初期 concurrency=1 扫描 | 128、256、512、1,024 | 64 | 1 | 每档 4 | 四档均达到目标并通过有效性检查 |
| 初期 concurrency=4 扫描 | 256、512、1,024 | 128 | 4 | 每档 8 | 三档均达到目标并通过有效性检查 |
| 低负载开发门 | 8,192 | 1,024 | 16 | 32 | 达到目标后进入普通负载 |
| 普通负载开发门 | 32,768 | 1,024 | 32 | 64 | 达到目标后进入 AgentX 轨迹 |

初期 concurrency=1 扫描先覆盖四种短输入长度；只有四档均达到目标，才进入初期 concurrency=4 扫描。初期 concurrency=4 扫描通过后，才进入低负载和普通负载开发门。任一阶段失败时，保留失败产物并回到诊断，不跳过失败条件直接进入下一阶段。

阶段 2 的 concurrency 是 AIPerf 客户端的在途请求数。每个档位按该 concurrency 施加压力，并记录请求成功、排队和完成情况；服务端内部调度由服务自身决定，不作为阶段 2 的输入参数。

## 性能目标和参考基准

每个默认矩阵档位都要事先填写目标指标和判定值。目标来源按以下优先级处理：

1. 用户提供同一模型、同一量化、同一设备/拓扑和同一请求合同下的目标值；
2. 用户未提供目标时，使用 vLLM-Ascend 对同一模型在相同输入长度、输出上限、concurrency、sampling、streaming、warmup、重复次数和资源条件下的结果作为参考；
3. 参考条件不能完全匹配时，只能作为 comparison reference，必须记录差异，不能自动转成通过门槛。

至少记录 TTFT、ITL/TPOT、E2E output token throughput、成功率和实际请求数。用户必须指定哪些指标用于通过以及允许的差异范围；没有用户目标或可比 reference 时，结果标记为 `exploratory`，不能宣称性能达标。

## 初期 concurrency=1 扫描

下面命令使用默认的 concurrency=1 合同。四个输入长度分别保存独立 artifact；如果用户提供不同长度或请求数，只替换变量和合同，不改变执行顺序。

```bash
export INITIAL_CONCURRENCY1=1
export INITIAL_CONCURRENCY1_REQUEST_COUNT=4

for ISL in 128 256 512 1024; do
  "$AIPERF_BIN" profile \
    --url "$AIPERF_URL" --model "$AIPERF_MODEL" \
    --tokenizer "$AIPERF_TOKENIZER" --endpoint-type chat --streaming \
    --prompt-corpus coding --isl "$ISL" --isl-stddev 0 --osl 64 \
    --num-prompts "$INITIAL_CONCURRENCY1_REQUEST_COUNT" \
    --request-count "$INITIAL_CONCURRENCY1_REQUEST_COUNT" \
    --concurrency "$INITIAL_CONCURRENCY1" \
    --random-seed 20110001 --extra-inputs ignore_eos:true \
    --artifact-dir "$AIPERF_OUT/initial-concurrency1-isl${ISL}"
done
```

## 初期 concurrency=4 扫描

只有初期 concurrency=1 扫描达到目标后才执行下面的三档。默认 concurrency 为 4，正式请求数为 8。

```bash
export INITIAL_CONCURRENCY4=4
export INITIAL_CONCURRENCY4_REQUEST_COUNT=8

for ISL in 256 512 1024; do
  "$AIPERF_BIN" profile \
    --url "$AIPERF_URL" --model "$AIPERF_MODEL" \
    --tokenizer "$AIPERF_TOKENIZER" --endpoint-type chat --streaming \
    --prompt-corpus coding --isl "$ISL" --isl-stddev 0 --osl 128 \
    --num-prompts "$INITIAL_CONCURRENCY4_REQUEST_COUNT" \
    --request-count "$INITIAL_CONCURRENCY4_REQUEST_COUNT" \
    --concurrency "$INITIAL_CONCURRENCY4" \
    --random-seed 20110002 --extra-inputs ignore_eos:true \
    --artifact-dir "$AIPERF_OUT/initial-concurrency4-isl${ISL}"
done
```

## 低负载和普通负载开发门

初期两组扫描通过后执行低负载和普通负载。下面是默认输入/输出/concurrency 合同；用户明确指定的条件优先于默认值。

```bash
# 低负载：输入 8,192，输出上限 1,024，concurrency 16。
"$AIPERF_BIN" profile \
  --url "$AIPERF_URL" --model "$AIPERF_MODEL" \
  --tokenizer "$AIPERF_TOKENIZER" --endpoint-type chat --streaming \
  --prompt-corpus coding --isl 8192 --isl-stddev 0 --osl 1024 \
  --num-prompts 32 --request-count 32 --concurrency 16 \
  --random-seed 20100003 --extra-inputs ignore_eos:true \
  --artifact-dir "$AIPERF_OUT/low-isl8192-concurrency16"

# 普通负载：输入 32,768，输出上限 1,024，concurrency 32。
"$AIPERF_BIN" profile \
  --url "$AIPERF_URL" --model "$AIPERF_MODEL" \
  --tokenizer "$AIPERF_TOKENIZER" --endpoint-type chat --streaming \
  --prompt-corpus coding --isl 32768 --isl-stddev 0 --osl 1024 \
  --num-prompts 64 --request-count 64 --concurrency 32 \
  --random-seed 20100004 --extra-inputs ignore_eos:true \
  --artifact-dir "$AIPERF_OUT/normal-isl32768-concurrency32"
```

四个开发门都要检查成功/错误/取消、实际输入输出 token、TTFT、ITL、请求总时延、输出吞吐、concurrency 和用户/reference 目标。低负载或普通负载达标后，才进入 AgentX 长时轨迹测评。

## 基础场景代理

根据阶段目标只加载需要的文件：

| 文件 | 观察问题 | 主要变量 |
| --- | --- | --- |
| [冷长 Prefill](fixed/cold-prefill.md) | 突发长输入是否被 Prefill 排队或容量限制拖慢 | 输入长度、冷缓存、并发、TTFT |
| [热前缀小增量](fixed/warm-prefix.md) | 已复用长历史时新增少量 token 是否仍长时间等待 | 前缀命中、增量长度、TTFT、计划授权前等待 |
| [短输出与稳定 Decode](fixed/decode-boundaries.md) | 固定收尾等待是否放大短输出 ITL，长输出是否进入稳定步态 | 输出上限、最后流间隔、ITL、Decode 时长 |

原始 AgentX 轨迹还包含混合并发、父子 Agent 扇出/回收和 P/D 状态恢复等因素。固定命令不能复现这些关系；此阶段只用于缩小假设空间。

其中“Decode 端已有前缀、Prefill 端无法恢复前缀”的状态恢复场景需要服务端 P/D 日志和真实缓存状态，固定 `profile` 命令不提供可靠模拟；发现该症状时转到 [症状路由树](../../../methodology/diagnostics/symptom-routing-tree.md)，不要把人工前缀命中结果当作替代。

## 晋级规则

固定长度结果只在服务合同、身份、资源和缓存条件一致时用于 before/after 比较。若只在局部场景改善，先记录假设和反例，再决定是否进入 AgentX 轨迹；不要因固定长度吞吐提高就自动宣称真实工作流达标。
