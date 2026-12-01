---
id: "ref-aiperf-serving-benchmark"
kind: "reference"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-21"
owner_role: "serving-optimization-maintainers"
related: ["ref-serving-benchmark-contract", "ref-serving-benchmark-fixed", "ref-serving-benchmark-trace"]
sources: ["https://github.com/SemiAnalysisAI/agentx-harness", "https://inferencex.semianalysis.com/zh/agentx/methodology", "https://huggingface.co/datasets/semianalysisai/cc-traces-weka-062126"]
tags: ["aiperf", "agentx", "streaming", "benchmark"]
---

# AIPerf 测评客户端

## 能力边界

AIPerf 是 `agentx-harness` 安装后的命令名。它可以对 OpenAI 兼容服务发起普通固定长度压测，也可以回放固定版本的 AgentX 多轮轨迹并保存请求级产物。它不负责启动待测模型、清理服务端 KV cache、识别服务的 P/D 部署模式、采集设备泳道或判断模型回答正确性；这些动作由服务执行器和任务合同负责。运行前必须先确认 `pd-hybrid` 或 `pd-disaggregated`，并在 artifact 身份中记录。

如果任务还需要跨硬件、跨框架或跨配置自动调度，可由 InferenceX 组织测试矩阵和 Runner，再让 AIPerf 执行单个服务测评。两者的版本、配置和产物边界要分别记录；本 Blueprint 只定义 Serving 测评合同，不假定已经完成两个项目的环境集成。

## 安装前置条件

- Python 3.11–3.13，建议 3.12；
- 已安装 `uv`；
- 已有可访问的模型服务；
- 可加载与服务模型匹配的 tokenizer；
- 若使用公开轨迹，准备数据集下载或离线缓存能力。

```bash
git clone https://github.com/SemiAnalysisAI/agentx-harness
cd /path/to/agentx-harness
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e .
aiperf --help
```

首次运行 AgentX 轨迹可能需要下载数据、重建消息和分词；这段准备时间不应混入正式性能窗口。

## 两种模式

### 普通固定长度模式

```bash
aiperf profile \
  --url "$AIPERF_URL" \
  --model "$AIPERF_MODEL" \
  --tokenizer "$AIPERF_TOKENIZER" \
  --endpoint-type chat \
  --streaming \
  --concurrency 4 \
  --request-count 20 \
  --isl 1024 \
  --osl 128 \
  --artifact-dir "$AIPERF_OUT/basic"
```

`--isl` 和 `--osl` 是合成请求的目标长度设置，实际输入可能因模板变化而有少量偏差，实际输出也可能自然 EOS。`--concurrency` 是客户端同时在途请求数，不等于服务端 batch；`--streaming` 用于获得首块和后续流式事件。

### AgentX 多轮轨迹模式

```bash
aiperf profile \
  --scenario inferencex-agentx-mvp \
  --url "$AIPERF_URL" \
  --model "$AIPERF_MODEL" \
  --tokenizer "$AIPERF_TOKENIZER" \
  --endpoint-type chat \
  --public-dataset semianalysis_cc_traces_weka_062126 \
  --concurrency 4 \
  --use-server-token-count \
  --streaming \
  --extra-inputs ignore_eos:true \
  --cache-bust first_turn_prefix \
  --benchmark-duration 1800 \
  --random-seed 20260707 \
  --artifact-dir "$AIPERF_OUT/agentx"
```

轨迹模式中的 concurrency 表示同时活跃的会话树；一棵树可因子 Agent 并行产生多个在途 HTTP 请求。它不是服务端 active batch，也不等价于设备执行 batch。`--use-server-token-count`、`ignore_eos`、`cache-bust` 和 `--max-context-length` 是否使用，必须写入任务合同并在对照中保持一致。

## 产物与有效性

每个场景使用独立 `--artifact-dir`，保留 JSON、CSV、日志、命令和退出状态。结果分析先检查 `submission_valid` 及无效原因，再统计成功、HTTP 错误、取消和窗口结束未完成的请求。只看成功请求会系统性遗漏最慢请求。

理论前缀缓存命中是轨迹根据共享块计算的理想复用比例：

```text
theoretical_prefix_hit = 100 × 理论命中前缀块总数 / 输入块总数
```

它不是服务端实际 KV 命中率。正式报告应同时保留服务端命中、P/D 传输或状态日志（若可用）。

正式窗口、数据集版本、seed、服务配置和资源分母改变后，旧结果只能作为历史观察，不能直接作为同条件对照。
