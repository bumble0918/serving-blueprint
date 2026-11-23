# 证据产物

## perf-methods

性能方法证据至少包含源码和工具链身份、任务输入、设备和拓扑、warmup、rounds、计时边界、原始样本、统计量、失败请求、状态/cache 协议和 comparator。报告完整 entry、Host call、device interval、task union、stage window 和 simulator estimate 的含义。

## trace

Profiling 证据包含 raw fragments、manifest、窗口、rank/device 映射、PID/TID、request/batch/invocation 关联、clock domain、capture loss、parser 版本和清理结果。渲染后的 Chrome 文件不能替代 raw capture。

## correctness

正确性证据包含输入和状态身份、reference/comparator、容差、输出和状态检查、shape/tail/offset、重复调用、取消/失败、prefix、mixed、speculative 和资源生命周期覆盖。短文本或 CPU compile 只能标记为 smoke 或诊断。

## delivery

交付证据包含最终源码/二进制身份、依赖、权重和 runtime 外部位置、启动和停止、普通与流式请求、并发、资源清理、独立目录重放、性能和完整质量结果。Blueprint 和 profiling 原始资料不能被隐式打入受限服务包。
