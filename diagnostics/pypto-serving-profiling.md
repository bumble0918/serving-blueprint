---
id: "diag-pypto-serving-profiling"
kind: "diagnostic"
status: "complete"
evidence_level: "source-reviewed"
related: ["scn-serving-optimization", "diag-e2e-trace", "wf-pypto-optimization"]
tags: ["pypto", "serving", "profiling", "ttft", "tpot"]
---

# PyPTO Serving 端到端 Profiling

开始前读取 Serving Profile 设计、插桩合同和 Host trace 合并合同，再使用 skills/opt-pypto-serving/serving-e2e-profiling/ 完成具体采集。

## 适用现象

TTFT、TPOT、ITL、goodput 或设备利用率低，原因可能来自请求排队、准入、batch 组成、chunk、sampling、Host 准备、runtime dispatch、通信、device execution 或回收。

## 采集顺序

1. 固定模型、权重、源码和工具链、拓扑、请求、sampling、prefix、chunk、warmup、统计量和 profile 窗口。
2. 采集显式 serving profile，覆盖 request、scheduler、worker、runtime 和 SSE 生命周期。
3. 采集每个实际 rank 的 Host STRACE，确认 PID/TID、rank/device 映射、host monotonic 时钟、单位和丢失计数。
4. 关联 `request_id → batch_id → invocation_id → rank/device/task`，区分 pure P、pure D、mixed、draft、verify 和 restore。
5. 使用根目录 `scripts/render_serving_strace.py` 生成同一 Host 时间轴，用 `scripts/trace_tools.py` 检查类别、关联字段、rank coverage、capture close 和 loss。

## 归因规则

Host wrapper 包含 device wait，不能当纯 device compute。device counter、whole-graph、kernel/PMU 和 simulator 需要单独的时钟与 invocation 证据。`/metrics`、access log、HTTP 200 和事后估算不能替代显式 profile。

队列长先查准入和容量。prefill 次数多先查有效 chunk、padding 和状态边界。decode 间隙先查 prepare、submit、sampling 和 reclaim。device entry 长再进入 [kernel 瓶颈诊断](kernel-bottleneck.md)。

## 输出

保存 raw fragments、manifest、窗口、rank map、PID/TID、运行版本、命令、丢失计数、清理结果、分析摘要和下一候选。profile 结果用于提出假设，干净 benchmark 用于决定性能。
