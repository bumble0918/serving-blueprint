---
id: "opt-scratch-lifetime"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'scratch', 'lifetime', 'retirement']
---

# Scratch Lifetime

## 适用条件

重复 dispatch 后 heap reuse 失败、scratch 全局保留导致 live set 大或 pipeline slot 不能及时回收时使用。先定位第一个 reuse/retirement 错误。

## 需要观察的事实

记录 creator、scope、FIFO retirement、oldest consumer、generation、异常路径和所有 alias reader。把 scratch 放到最小安全 scope，或设计明确的 slot lease、ready、last-reader 和 recycle 协议。

## 候选动作和实验设计

候选按局部 scope、分 tile slot、延迟释放和有界 ring 比较。固定工作量，记录 live bytes、heap peak、allocation/reuse 次数、wait、编译资源和 complete entry。不要只根据 allocation 次数宣称优化。

## 正确性和状态验证

覆盖重复调用、不同 shape、slot wrap、跨 rank、失败、取消、超时、shutdown、进程重启和恢复。poison 已释放区，检查所有真实 consumer 仍能读到原数据。

## 代价、反例和退出条件

不确定的 owner 或 failure cleanup 仍然存在时隔离 worker/domain，不能强制复用。容量收益和性能收益分别报告。

## 实验矩阵

比较全局 scratch、scope scratch、双槽和有界 ring，记录每种方案的 live bytes、reuse wait、allocation、reclaim 和错误恢复。先做重复调用，再做失败和取消。

## 相邻方法边界

M16 处理运行时 lifetime。M22 处理 compiler physical allocation alias，M17 处理独立容量耗尽，三者都需要不同的资源证据。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
