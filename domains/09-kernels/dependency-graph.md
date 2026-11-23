---
id: "opt-dependency-graph"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'dependency', 'graph', 'ordering']
---

# Dependency Graph 精化

## 适用条件

错误的 buffer-wide edge、重复 dependency metadata 或 inplace reader/writer 关系导致独立 work 串行时使用。先证明 gap 是 graph readiness 而非物理 core 饥饿。

## 需要观察的事实

为 exact invocation 列 producer、consumer、直接边、transitive edge、creator/lifetime edge、completion edge、读写 byte range 和 generation。区分保护数据顺序的边与保护 allocation 生命周期的边。

## 候选动作和实验设计

先做只读 graph 分析，再删一组有完整证明的冗余边。候选需要保留所有真实 reader、尾部 writer、empty completion、异常和取消路径。比较 ready count、dispatch gap、dependency pool、core occupancy、task duration 和 complete entry。

## 正确性和状态验证

用不同 producer/consumer 速度、重复 dispatch、buffer wrap、inplace、非整块 tail、失败和取消测试。检查被删边没有把旧 generation 的数据暴露给新 consumer。

## 代价、反例和退出条件

边减少但 ready work 不增加、core 仍被其他资源占用或 lifetime 证明不足时拒绝。减边不能以偶现正确性或遗漏 completion 换取。

## 实验矩阵

为每个待删边保留原图、候选图和 ownership ledger。分别测 ready work、dispatch gap、依赖池、峰值和完整时间，防止只看 graph size。

## 相邻方法边界

依赖顺序属于 M14，提前 staging 属于 M15，creator retention 属于 M16。一个边同时承担多个语义时拆开证明，不能用一个卡片结论覆盖。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
