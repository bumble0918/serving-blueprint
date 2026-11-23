---
id: "opt-selective-fusion"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels", "opt-region-boundary", "opt-shared-preprocessing", "opt-cube-tile-budget"]
sources: ["https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/cube-tile-tuning.md#decouple-conflicting-fragments", "references/artifacts.md#perf-methods"]
tags: ["kernels", "m09", "fusion", "split", "predecessors", "alias-lifetime"]
---

# 选择性融合与拆分

来源方法编号：M09；原始方法资料的获取和版本登记待后续补充。不同来源的同源重述不构成两份独立性能证据。


## 具体改动与适用性

改动前，相邻RoPE/permutation、matmul/cast/residual通过GM或独立任务交接；改动后，在数据已ready且复用大于成本时融合，反之把资源/tiling冲突的巨核拆开。适用大中间流量、重复load、频繁producer-consumer边界。若预处理在每个consumer重复，先考虑共享一次，直接融合进所有消费者可能把重复工作永久固化。

## 修改步骤与有限试验

先逐边界列省掉的bytes/dispatch、公共rounding、所有predecessor和live buffers。候选一只融合layout/无损permutation与producer，候选二融合带数值epilogue，候选三保留拆分并独立调tile；不要一次混入worker/精度变化。RoPE→even/odd permutation可在保留原BF16舍入后重排，不能把舍入挪到残差之后。matmul结果接residual时检查残差是否晚到、输出padding是否全初始化，以及每个public output是否仍被发布。

融合改变task predecessor的并集：早ready的producer会被consumer独有晚输入拖后，也可能新添未flagged直接WAIT producer而失去early staging。用matching predecessor→result interval解释机制，完整entry正常计时决定晋级；更短独立fused core不能证明服务收益。pipeline slot增加Vector reader时，必须等最后alias reader完成才free；如果提前free，就要有独立拷贝证明不再alias。

## 观测、验证与退出

计入新增live UB/Acc、workspace、转换、同步、code size、lost occupancy、并行性和编译成本。完整entry后若producer span更短却总时间不变，重新看晚到关键分支。验证原rounding边界、零padding、nonzero offsets、buffer重用、mutation顺序和取消；不缩紧reference域也不放宽容差。融合回归时恢复GM边界或仅保留无损layout部分，确保ABI/完成token仍覆盖全部任务。

## 来源与证据边界

原方法M09初始MLA只属探索候选；后续C2A的rounding-preserving RoPE/permutation与输出epilogue有独立精确检查及完整entry结果，但整体收益还含调度/投影。SWA的fused独立core更快而whole leaf不赢，说明原gather已被隐藏且融合晚等Q；此反例不能省略。[Qwen §1.5、§2.1](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md) 提供实际融合限制与extern边界，[Cube Tile Tuning / Decouple conflicting fragments](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/cube-tile-tuning.md#decouple-conflicting-fragments) 支撑拆分以开放调参轴。目标服务收益仍为假设，不能把历史百分比相加。
