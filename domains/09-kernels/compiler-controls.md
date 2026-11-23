---
id: "opt-compiler-controls"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'compiler', 'passes', 'controls']
---

# 编译控制和生成证据

## 适用条件

需要确认 pass、allocation、layout、AIV、predication、barrier、compile cache 或 generated code 是否响应源码改动时使用。

## 需要观察的事实

复制原始 compile config，只打开回答当前问题所需的 pass dump、memory report 或 DFX。按 pass name 比较 IR、allocation、copy、event、launch 和最终 native code。

## 候选动作和实验设计

建立 baseline/candidate 的 artifact manifest，确认实际 source、config、cache、output dir 和 build result。每个 dump 必须说明它改变了哪些执行条件，不能把诊断 compile 当正式时间。

## 正确性和状态验证

删掉额外 dump、tag 和 probe 后重编译，重跑受影响 correctness 和 clean metric。检查 cache identity、runtime option、ordinary path 和最终 package。

## 代价、反例和退出条件

compile-only、pass name 改变或缺少最终 code 差异只能作为未决诊断，不直接接受。

## 实验矩阵

为每次诊断建立 baseline/candidate artifact manifest，比较 pass、IR、allocation、native code、cache hit 和 runtime option。删除诊断开关后重复 compile 和 clean run。

## 相邻方法边界

M24 只提供生成证据和控制方法。真正的依赖、容量和 buffer 变化分别进入 M14、M17、M22。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
