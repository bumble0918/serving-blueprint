---
id: "opt-distributed-dataflow"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'distributed', 'communication', 'rank']
---

# Distributed Dataflow

## 适用条件

目标 operator 本身包含通信，payload、metadata、wait 或 publisher core 占用成为关键路径时使用。单设备 operator 走其他卡。

## 需要观察的事实

建立 rank→peer→epoch 的 payload、metadata、notify、wait、reduce、publication、completion 图，记录真实 token distribution、rank skew、设备映射和 signal ownership。

## 候选动作和实验设计

先合并 metadata/transfer，再试 bounded worker、独立 wait、publication 与 compute overlap。保持 payload 完成后 notify、每个 consumer 的 wait、cross-rank ordering 和 error poison。记录 per-rank wall、同步 step max、通信 bytes、wait occupancy 和 complete entry。

## 正确性和状态验证

覆盖均匀/不均匀 rank、空 payload、短尾、重复 epoch、timeout、部分 dispatch、rank failure、重建和取消。检查远端 consumer 完成前不能回收或覆盖窗口。

## 代价、反例和退出条件

最快 rank 下降但同步 step 不变，或等待从一个 rank 转移到另一个 rank 时，结论标为局部或拒绝。

## 实验矩阵

至少覆盖均匀 rank、单 rank 慢、metadata 多、payload 多和空 payload。报告 per-rank max、fastest rank、同步 step、通信 bytes、wait occupancy 和 Host skew。

## 相邻方法边界

跨 rank 的 graph/dataflow 属于 M18，单设备 pipeline 属于硬件 pipeline，普通 buffer lifetime 属于 M16。通信 overlap 不能通过删除 notification 获得。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
