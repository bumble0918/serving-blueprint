# 测量、Profiling 与证据合同

## 固定测量边界

先确认真实 callable、reference、comparator、benchmark entry、输入、状态、准备边界、同步边界、设备、拓扑、warmup、rounds、统计量和 acceptance。baseline 可以来自 PyPTO、native 或其他 framework，但逻辑工作量和公开输出合同必须匹配。

| 指标 | 含义 | 使用限制 |
| --- | --- | --- |
| synchronized Host call | 准备后调用到确认完成 | 包含提交和等待，不是纯 Host 计算 |
| device event interval | 实际 device event 之间 | 要核对 replay、刷新和 event 语义 |
| device entry window | 一次 invocation 的相关首尾边界 | 必须说明是否含 dispatch gap |
| task duration sum | 选定 task duration 的和 | 重叠会重复计算 |
| per-core union | 同一规则下的时间 union | 不等于 entry latency |
| stage window | tagged stage 的包络 | 与 finish delta 不是同一量 |
| simulator/PMU/model estimate | 解释 pipe、资源或单 kernel | 不能当 production latency |

不要相减独立测得的 median，也不要把一个已包含 device wait 的 Host span 再和 device interval 相加。空样本、timing disabled 或只有 HTTP 200 都不能建立性能结论。

## baseline 和 candidate

固定输入 bytes/seed、初始状态、cache/residency、请求集合、设备、环境和源码。异步、通信 epoch、动态 routing、KV 和 recurrent state 按合同 reset 或 advance。baseline/candidate 交错或 ABBA 运行，保留所有 raw samples、失败、异常、重复 baseline 漂移和统计口径。

同一 case 集合、相同 sample 数、相同 comparison context 和相同 validation 结果才能进入描述性比较。优先报告任务规定的 metric，同时保留 median、mean、p10、p90、p99、spread 和成功数。小收益进入不确定状态，不能靠挑选最快轮次晋级。

## 从 serving trace 定位 kernel

关联 `request_id → batch_id → invocation_id → rank/device/task`。覆盖 request arrival、queue、admission、prepare、P/D 组成、chunk、prefix、bind、H2D、submit、completion、D2H、sampling、detokenization、SSE send 和 reclaim。

区分 pure prefill、pure decode、mixed target、draft、verify 和 restore。记录真实 B、R、有效行、position、offset、chunk、prefix hit、MTP 和 rank mapping。名称包含 mixed、总 batch 或少量 tail event 都不能证明覆盖。

默认 Host view 使用同一 host monotonic 时钟合并 serving/client 与所有 rank 的 Host STRACE。不同 host、MONOTONIC_RAW 和 device counter 留在独立 view，不能把首个 event 对齐到零。Host run 含 device wait，不能标注成纯 kernel。

## Trace 采集规则

显式 serving profile 必须在 warmup 后、限定窗口内打开和关闭，保留原始 fragment、manifest、PID/TID、rank/device 映射、worker-ready、请求数、丢失/overflow 计数和清理状态。采集修复证明工具链，不能直接证明模型正确或产生性能收益。

Host STRACE parser 需要确认字段、单位、clock、PID、TID、name、timestamp、duration、invocation 和 handle。`clk=dev` 不能直接混入 Host view。每个实际 rank 都要有覆盖，缺失记录标记 unknown，不能填零。

使用 `scripts/render_serving_strace.py` 合并 serving Chrome trace 与 native Host STRACE，使用 `scripts/trace_tools.py` 检查类别、时钟、关联字段、rank coverage、capture loss 和 recorder close。工具输出的 `analysis_ready` 只表示结构检查通过，不能表示正式性能通过。

## 选择 profiling 层级

1. 先看已有 compile report、验证输出和正式 benchmark。
2. 再看重复 device benchmark、Host/device swimlane 和关键路径。
3. 需要机制解释时收集 PMU、生成代码、memory report、dependency graph 或 simulator。
4. 只有问题无法通过低侵入证据回答时，才增加 device instrumentation 或 extern kernel probe。

每次 capture 说明它是否改变 scheduler、state、cache、early staging、编译和 runtime。mutable graph、KV、GDN、MTP 或 recurrent state 不能直接执行第二遍作为 timing helper，除非有隔离和完整恢复协议。

## 候选和结论

每个候选包含 hypothesis、evidence window、预计节省、增加的 storage/sync/numerical risk、代码变更、correctness、clean benchmark、资源峰值和覆盖限制。局部 task 变快但完整 entry、Host call 或 serving 指标不变时，记录局部结果并拒绝端到端晋级。

性能通过必须绑定同一源码、安装栈、权重、输入、状态、设备、请求、统计和 validation contract。环境更新、verifier 更新、输入改变或候选继续修改后，旧结果只能作为历史记录，不能作为当前制品的通过证据。

## 便携 JSON 比较记录

`scripts/compare_results.py` 接受每个 case 一条记录，记录 `source`、`comparison`、`validation` 和 `samples_us`。comparison 至少包含 workload、reference、acceptance、platform、device、toolchain、metric、unit、warmup 和 cache policy。脚本拒绝 case 集合不一致、样本数不一致、比较上下文不同、无效数字和 validation failure。
