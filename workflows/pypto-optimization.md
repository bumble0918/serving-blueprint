---
id: "wf-pypto-optimization"
kind: "workflow"
status: "complete"
evidence_level: "source-reviewed"
related: ["scn-serving-optimization", "diag-pypto-serving-profiling", "diag-kernel-bottleneck", "wf-baseline-acceptance"]
tags: ["pypto", "serving", "kernel", "profiling", "iteration"]
---

# PyPTO Serving 与 Kernel 优化工作流

## 路由

```text
任务合同
→ 场景
→ 诊断
→ 领域卡
→ 实现指导
→ 候选 correctness
→ clean benchmark
→ 接受/拒绝/未决
→ feedback / experiment
```

## 阶段门禁

| 阶段 | 必须完成 | 产物 |
| --- | --- | --- |
| 合同 | 冻结模型、请求、状态、设备、工具链、指标和验收 | 输入摘要、版本和合同 hash |
| 基线 | 原始实现正确，输入和状态可重放 | reference、raw samples、失败记录 |
| 诊断 | 说明瓶颈所在层并保留反例 | trace、窗口、归因和 hypothesis |
| 选择 | 选择一张场景相关 domain card | 适用性、代价和预计影响 |
| 实施 | 在隔离编辑面完成单一机制候选 | source diff、compile/runtime identity |
| 回归 | 覆盖改变的 shape、状态、边界和资源 | correctness、state、capacity |
| 测量 | 原合同 clean A/B，保留 baseline drift | raw samples、统计、失败和资源 |
| 决定 | 按事前条件采用、拒绝、回滚或未决 | feedback、实验摘要和限制 |

## 服务到 kernel 的交接

只有 serving trace 和 device evidence 都指向 operator，才进入 `domains/09-kernels/`。kernel 局部收益必须重新在 serving 原始请求合同测量。服务 Host、runtime、通信和状态问题继续使用对应服务领域卡。

## 组合和回写

每轮先测单机制，组合 winner 后重新测量，不相加历史百分比。新的事实先写 `feedback/`，维护者审阅后再进入领域卡或 `experiments/`。失败、无收益、不适用和未完成都保留。
