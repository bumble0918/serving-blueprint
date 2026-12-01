# Serving Profile 设计

本目录定义 serving 系统如何产生可用于性能归因的端到端 Host profile。它服务于请求、调度、Worker、runtime、sampling、输出和状态回收的联合分析，最终把 serving trace 与每个实际 rank 的 Simpler Host STRACE 放到同一个 Perfetto 时间轴。

默认观察范围截止到 Simpler Host。Host wrapper 可能包含设备等待，不能把它当成纯 Host CPU 时间，也不能从中推导芯片级 kernel 时间。

## 与 profiling skill 的关系

领域文档规定服务系统需要提供什么事件、身份和生命周期合同。skills/opt-pypto-serving/serving-e2e-profiling/ 负责按合同启动采集、转换 Simpler 日志、生成 manifest、合并 trace 和分析结果。pypto-serving 仓库中的 profile-serving-simpler-swimlane skill 提供对应 runtime 的具体接线方式。

~~~text
profile 设计合同
  → serving 插桩
  → 有界 profile session
  → serving trace + Simpler Host STRACE
  → Host 时间轴合并
  → trace 完整性检查
  → 瓶颈假设
  → 关闭插桩后的 clean benchmark
~~~

## 阅读顺序

- 需要决定事件和字段时，读取 instrumentation-contract.md。
- 需要设计启动、停止、Worker flush 和 fragment 合并时，读取 lifecycle.md。
- 需要处理 request、batch、invocation、rank 和异步 step 关联时，读取 correlation-and-identity.md。
- 需要合并服务 trace 与 Simpler Host STRACE 时，读取 host-trace-merge.md。
- 需要判断 trace 是否能用于归因和如何隔离采集开销时，读取 quality-and-overhead.md。

## 最小交付

一个可用于 serving 优化的 profile 交付物包含：

- serving 进程和 Worker 的 Chrome trace
- 每个实际 rank 的原始 Host STRACE
- Simpler Host swimlane 转换结果
- profile manifest
- request、batch、step、invocation 和 rank 的关联证据
- host monotonic 时间域和单位
- profile window、warmup、workload 和版本身份
- 丢失记录、异常、关闭和 flush 状态
- 通过 trace 完整性检查的分析摘要

profile 用于回答哪个层级暴露了延迟。正式 TTFT、TPOT、ITL 和吞吐必须在关闭诊断插桩后用同一请求合同重新测量。
