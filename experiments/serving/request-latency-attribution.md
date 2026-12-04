# 请求级 Host 与 Device 归因

## 触发条件

TTFT 或 TPOT 落后于同负载基线，单轮模型计时和全局 CPU 利用率难以解释差距。用有身份的请求时间窗定位延迟，再决定改 Serving 还是 Device。 [端到端 Trace 诊断](../../diagnostics/e2e-trace.md) · [Serving 采集方法](../../skills/opt-pypto-serving/serving-e2e-profiling/SKILL.md)

## 对照设计

1. TTFT 从到达到首个发布 token，区分排队、准入、Prefill 执行和首包发布。服务端 TPOT 按每条至少含两个输出 token 的请求取首末 token 时间差，分母为实际输出 token 数减一。
2. 按总 TPOT 排序，以同一组请求和插值权重分解各分位。用请求、批次、调用、rank 身份关联时序。将窗口拆为互斥区间，记录纯 Decode、Mixed、Host 准备、运行时等待与结果发布。多 rank 对齐到同一时钟后按区间并集去重。
3. 对疑似 Host 等待的阶段同时记录墙钟和同一线程的 CPU 时间，核对它与线程调度、锁或原生调用的关系。设备跨度采用工具给出的设备时间边界。单列客户端传输和接收时间。

## 观察与判断

Host 墙钟显著高于线程 CPU 可以指引进一步查等待。确定线程调度、锁竞争或 runtime 同步需要直接证据。混合批耗时包含该请求必须做的 Decode 工作，优化上限应以可缩短的关键区间估算。

用干净线上测量给出最终性能，诊断 trace 用于解释差距。附请求覆盖、时钟边界和缺失计数。比较不同框架时标明测量跨度的起止定义，使用边界相符的窗口计算差值。 [Decode 空档诊断](../../diagnostics/decode-idle.md) · [基准分析](../../validation/performance/serving-benchmark/analysis.md)
