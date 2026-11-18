---
id: "diag-decode-idle"
kind: "diagnostic"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["chain-decode-pipeline", "opt-host-device-overlap", "opt-dispatch-amortization", "opt-bounded-inflight", "diag-device-path", "diag-state-maintenance", "impl-dfx"]
sources: ["references/source-registry.md#src-serving", "references/source-registry.md#src-simpler", "references/source-registry.md#src-shared-skills", "references/source-registry.md#src-pypto"]
tags: ["decode", "host-gap", "async"]
---

# Decode 空闲与 Host 开销

## 问题与必要身份

先证明有 ready 请求，且并非冷加载、编译、无流量或慢客户端。记录同一次 dispatch 的序号、请求集合、有效 B、程序/制品身份。
profiler 开关和捕获轮次进入身份：PyPTO two-pass 捕获可改变状态和异步行为，不能把带诊断执行的吞吐当正式分数。

## 最小时间线

| 事件/指标 | 边界与用途 |
| --- | --- |
| ready / prepare_start/end | 区分排队和 Host 输入/metadata 准备 |
| submit_start/return | 包含绑定、上传、准入等可能阻塞，不等于 kernel launch |
| device_start/end | 同一实际图的设备完成边界，不能把所有 kernel duration 相加 |
| result_publish / consume | 结果可见、采样与推进请求的时刻 |
| reclaim_start/end | 上传、buffer、状态和请求回收 |
| queue depth / effective B / HBM | 排除供给不足、低效 padding 和资源压力 |

Host 时间使用共同 monotonic 时钟；设备时钟通过来源工具校准，不手工拼接原始 cycle。
跨进程保留 dispatch/request 关联，不能仅按最近时间戳猜配对。

## 判别树

1. **有 ready，但 submit 之前空闲**：分解 tokenizer、metadata、采样结果读回、状态初始化/搬迁。检查哪些工作可不依赖未来 token 提前做。
2. **submit 内耗时高**：区分图构建、上传、metadata frame 等待和 runtime admission；仅改 run→submit 不保证收益。
3. **submit 已返回但设备尚未启动**：查 Runtime 队列、前序运行、错误或调度；不要继续堆更多在途任务。
4. **设备运行内部有空洞**：查 task 依赖、派发粒度、核资源和通信；转 chip critical path，再决定 early dispatch/融合/kernel。
5. **设备已结束但下一步晚**：查结果发布、采样、文本/API、reclaim；必要时将可推迟回收移出关键路径。

## 反证与成本上限

若设备持续忙且有效工作充足，Host 异步化可能无收益。理想步时间可近似受 max(独立 Host 工作, Device 工作)+不可重叠依赖支配；只能作为上限估计。
不用平均 host wall − device wall 直接认定可隐藏时间：两者边界、等待和并发可能不同。
对一个假设做最小隔离探针，并用干净正常服务确认。禁用昂贵日志时重测，不凭插桩数字晋级。

## 诊断产出

给出有身份的时间窗、气泡暴露时间、原因与反证、下一项测量、候选层次和置信度。
[DFX 指南](../implementations/runtime-simpler/dfx-tools.md) 提供现有采集入口；[异步卡](../domains/04-runtime/host-device-overlap.md) 仅在因果成立时使用。

采集与关联方法见 [端到端 Trace](e2e-trace.md)；按当前问题选择窗口，区分工具检查与真实设备证据。
