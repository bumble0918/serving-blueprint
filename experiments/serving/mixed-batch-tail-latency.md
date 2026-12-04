# 运行优先与 Mixed 批尾延迟

## 触发条件

已准入的长输入在相邻 Prefill 分块之间长期等待，或只剩少量输出的流在长 Mixed 批前已就绪，下一次发布却跨越了整批执行。分别确认两个现象涉及的请求和批次，再决定要优先缩短哪个窗口。 [Mixed 诊断](../../diagnostics/mixed-prefill.md) · [调度器设计](../../domains/serving-system-design/architecture/scheduler.md)

## 对照设计

1. 固定请求、到达规则、设备制品、缓存与采样策略。保存每轮预算、请求准入时间、实际 Prefill token 数、参与 Decode 的请求及发布时刻。
2. 针对分块等待，先给运行中的 Decode 和已准入 Prefill 分配预算，再从等待队列准入。只有预留成功的请求进入本轮计划。
3. 针对接近完成的流，先筛出具备执行条件且剩余输出较少的请求，再在候选内排序。比较长 Mixed 前增加有限服务机会的结果，记录保护消耗的批次和 Prefill 恢复时点。将这个变更单独与当时的调度基线比较。

## 观察与判断

运行优先可以使首批请求更早完成 Prefill，同时改变 Mixed 的数量、组成和后续 Decode 的等待。尾延迟案例中，先全局排序截断再筛短尾会漏掉原本可完成的请求。先筛再排序只能解决这类遗漏，受保护请求仍受实际可执行状态、生成上限和预算约束。

用 CPU 调度回放验证预算和取消、资源预留及等待队列的进度。线上同时检查 TTFT、TPOT、最长 token 间隔、吞吐和 Prefill 等待。用同一批尾部请求核对长间隔是否缩短，并复测高负载下的服务机会。选择符合当前目标和公平性要求的策略。 [请求级归因](request-latency-attribution.md) · [性能合同](../../validation/performance/serving-benchmark/contract.md)
