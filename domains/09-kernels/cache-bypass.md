---
id: "opt-cache-bypass"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'cache', 'l2', 'bypass']
---

# Cache Bypass

## 适用条件

大权重流复用低却驱逐邻近阶段 L2 数据，且实际目标 metric 包含受影响的 device/entry 时间时使用。先在真实 caller 统计 reuse window、权重流入字节、消费者间隔、cache policy 和邻近输入。

## 需要观察的事实

确认当前 PyPTO、Simpler、driver、backend 和目标硬件对 bypass 的实际支持，检查生成 instruction 或 runtime option。只对稳定、只读、不会被别的阶段立即复用的流式输入试验，保留普通访问作为 fallback。

## 候选动作和实验设计

固定 tile、worker、prefetch、layout 和请求。交错比较普通访问、bypass、局部 bypass，分别测 cold/warm、单阶段和完整 caller。保存 cache 观测、device entry、Host call、GM traffic 和其他被污染阶段的时间，不能只测一个热 microbenchmark。

## 正确性和状态验证

验证 coherence、DMA 顺序、非零 offset、tail、重复 invocation、权重更新、失败和进程重启。检查 bypass 不能绕过必要的 publication 或改变 output ABI。

## 代价、反例和退出条件

工作集过小、bypass provider 未生效、额外传输或邻近阶段反而 reload 时拒绝。只有生成代码/运行时证据和完整 metric 一致才接受。

## 实验矩阵

至少包含冷 cache、warm cache、相邻阶段复用和完整 caller 四组。每组交错 baseline/candidate，保存 raw cache counters、reload 事件和各阶段 entry，避免 bypass 只在单阶段看起来有效。

## 相邻方法边界

bypass 改变数据进入 cache 的方式，prefetch 改变数据进入 cache 的时间，resident inputs 改变 GM lifetime。三者只能在有独立证据时组合。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
