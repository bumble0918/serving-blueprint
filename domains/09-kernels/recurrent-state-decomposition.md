---
id: "opt-recurrent-state-decomposition"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'recurrent', 'state', 'snapshot']
---

# Recurrent State Decomposition

## 适用条件

scan、gated update 或 speculative state chain 串行化独立 preparation/output，或 chunk boundary 成本显著时使用。

## 需要观察的事实

写出真实 `state[i+1] = F(state[i], input[i])`，标明每个 output 读取 pre-update、post-update 还是 snapshot。定义 commit、rollback、generation、owner 和 next consumer ABI。

## 候选动作和实验设计

只分离不依赖当前 state 的准备、metadata 或输出，使用显式 snapshot 和有界 buffer。比较原始串行、局部 overlap、chunk 级 snapshot 和按长度 fallback，计入 snapshot copy、等待和回滚成本。

## 正确性和状态验证

覆盖跨 chunk、连续 decode、draft/verify accept/reject、EOS、取消、异常、状态交换、slot reuse 和不同长度。验证任何未提交状态都不会进入 prefix 或公共输出。

## 代价、反例和退出条件

state contract 不完整、snapshot 复制抵消收益或回滚不安全时保留串行 reference。

## 实验矩阵

覆盖 chunk size、状态长度、draft width、accept/reject、EOS、取消和恢复。把 snapshot copy、state transition、可并行准备和完整请求时间拆开。

## 相邻方法边界

M23 处理有序 state chain。M03 处理可合并的数值状态，domains/06-state 处理服务级所有权和 slot，三者不能混用。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
