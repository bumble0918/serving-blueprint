---
id: "opt-dependency-scope"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-runtime", "opt-host-device-overlap", "opt-task-granularity", "opt-selective-fusion", "opt-hardware-pipeline"]
sources: ["https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/language/02-manual_dependencies.md", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/dependency-and-scheduling.md"]
tags: ["runtime", "dependency", "synchronization", "alias"]
---

# 任务依赖范围、别名与同步消除

## 改动与适用

before 全 tensor 重叠或全局同步使无关任务串行；after 保留真实 RAW/WAR/WAW、可见性和最终 join，仅缩小不必要的依赖范围。适用于 deps/时间线证明假串行且任务有独立资源时；不能为了缩短 trace 删真实依赖，设备资源饱和时更多 ready 任务也未必提速。

## 支持与最小迁移

[Manual dependency primitives：auto/explicit 关系与作用域](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/language/02-manual_dependencies.md) 已提供自动跟踪与显式边，二者独立且最终为并集。先用默认自动跟踪生成 reference，并把依赖映射到真实 buffer 区间、alias 和读写方向。缺测量时先查 deps 捕获；已有 explicit deps 不能假定已替代 auto-tracking。

改动从一个可证明不冲突的调用参数开始：pl.no_dep(arg) 只对该次调用跳过跟踪；pl.at 的 no_dep_args 是 tensor 列表，deps 则是 TaskId，二者不能混用。依赖不可推导的 producer→consumer 用 pl.submit 返回 tid 和 deps 显式连接。manual_dep=True 是整个 tensor 生命周期，pl.manual_scope() 则整区域关闭自动跟踪；只有全部读写清单完整时才扩大范围。

共享 scratch 在下一写者前必须等待所有旧读者；页表数据依赖造成动态 offset 时，分配协议不重叠的证明也要覆盖取消/复用。分布式 HOST 层 deps 是 ordering-only，不保留 producer 资源，不能把边存在当成 lease 存在；该层不支持所有 L2 的 early/predicate/SPMD 选项。

## 调节与组合

先比较单条假边移除前后的 ready 时刻、join 和 buffer live range，再有限扩大；自动依赖成本、任务数量和资源争用一起计入。减少同步不等于允许 Host 提前读输出，也不等于可关闭缓存可见性屏障。

## 验证与退出

检查生成 deps/IR 确认只删除预期边，覆盖多迭代、尾块、别名、延迟 producer、跨 rank 与 scratch 早复用。独立数值/状态验证后做干净 E2E；发现偶发错、死锁或无法证明某 writer，就恢复 auto-tracking/显式 join。局部并行增加但无服务收益不晋级。

## 精确来源与缺口

固定 manual dependency 文档给接口和 HOST 限制；[依赖与调度：捕获校验和关键路径](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/dependency-and-scheduling.md) 给 capture/运行队列解释。目标模型的冲突矩阵和资源寿命证明需逐路径完成，不提供一键“关依赖”建议。
