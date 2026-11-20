---
id: "opt-compiler-buffer-isolation"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'compiler', 'buffer', 'allocation', 'war']
---

# Compiler Buffer Isolation

## 适用条件

逻辑独立 tile 因 compiler planner alias 产生 WAR/reuse wait，pipeline 因 allocator 复用被串行时使用。

## 需要观察的事实

固定 source、shape、dtype、compile options、target，追踪 IR pass、logical view、physical allocation、reader/writer、event、address 和 lifetime。先证明等待来自 allocation reuse 而非真实 data hazard。

## 候选动作和实验设计

只使用当前 planner 支持的 isolation、allocation 或 buffer control。比较原 allocation、局部隔离和必要的全局隔离，记录新增容量、live bytes、event、overlap、compile time 和 complete entry。

## 正确性和状态验证

覆盖不同 tile、tail、不同 pipeline depth、重复 compile、cache hit/miss、alias input/output、异常和多次 dispatch。检查 allocation identity 在每次编译和运行中可解释。

## 代价、反例和退出条件

只看到 IR 文本变化、没有 physical overlap 或容量代价过高时拒绝。

## 实验矩阵

使用相同 source 和 compile config 做 allocation identity 对照。观察 WAR/reuse wait 是否消失，同时记录 live memory、compile time、地址和最终 event。

## 相邻方法边界

如果 wait 来自真实 reader，回到 M14/M16。若 planner 不支持隔离，保留当前 allocation，不能伪造独立 buffer。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
