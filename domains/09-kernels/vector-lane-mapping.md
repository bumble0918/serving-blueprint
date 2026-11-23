---
id: "opt-vector-lane-mapping"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'vector', 'aiv', 'lane']
---

# Vector Lane 映射

## 适用条件

Vector preparation 串行、MIX/AIV 某条 lane 空闲，或窄 row loop 没有利用物理 AIV 时使用。先用生成代码和 Host/device trace 确认问题来自 lane ownership，不能由逻辑 block 数量推断物理并行。

## 需要观察的事实

记录物理 AIV row、每条 lane 的 branch、输入 shard、scale shard、output offset、ready/finish event 和跨 lane 的依赖。分别设计单 lane、独立 shard、协作 shard 三个候选，按有效行和实际 worker 数计算每条 lane 的工作，不为了填满 lane 引入无效 padding。

## 候选动作和实验设计

先只改变 lane 分配，保持 tile、dtype、layout、worker cap、同步和 public ABI。然后比较 lane-local scale、双 lane 协作和按 row 跨步三种实现。每次记录 Vector/Cube 时间、lane occupancy、MTE、scratch、同步和完整 operator entry，检查收益是否来自减少等待而不是改变输入。

## 正确性和状态验证

覆盖零行、一行、非整行、不同 scale group、尾部、第二 lane 独占、重复 invocation 和跨 lane marker。每个 output 只能有一个 owner，producer/consumer 和最终 completion 必须覆盖两条 lane。

## 代价、反例和退出条件

空工作、lane skew、额外 barrier、padding 和跨核通信成本使候选回退。只有物理 lane 证据、正确性和原始 metric 同时改善才采用，lane busy 增加本身不构成收益。

## 实验矩阵

先用固定总行数验证 lane 分配，再用小/中/大 active rows 和不同 scale group 验证是否存在 shape 反转。把单 lane 与双 lane 的计算、同步、尾部和 cache state 分开记录。

## 相邻方法边界

lane 只改变物理 Vector worker ownership。若主要成本是分块容量，转 M05；若主要成本是跨阶段等待，转 M09 或 M15；若主要成本是物理 bytes，转 M07。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
