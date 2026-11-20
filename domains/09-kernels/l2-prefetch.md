---
id: "opt-l2-prefetch"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'l2', 'prefetch', 'cache']
---

# L2 Prefetch

## 适用条件

后续阶段 reload-bound，且前置阶段存在足够独立计算隐藏 warm 时使用。先确认 reload 来自 cache eviction 而不是 producer 未完成、Host gap 或 layout 重排。

## 需要观察的事实

核对安装 API、driver、transfer provider、target 架构和 prefetch 的 scope、anchor、大小、对齐和生命周期。定义可复用静态权重集合、消费者 deadline、允许的额外带宽和自驱逐上限。

## 候选动作和实验设计

从无 warm 开始，依次试有界 warm、不同 anchor 和 set size。固定算子 tile、workers、请求和 cache state，记录 warm duration、reload 次数、L2 证据、MTE、关键路径和完整 operator 时间。多阶段调用要逐次确认 warm 是否真的覆盖消费者。

## 正确性和状态验证

覆盖工作集小于/等于/大于 cache、不同 shape、跨 invocation、并发 rank、动态权重和失败清理。检查过大的 warm 是否抑制其他关键数据，确认预取不会改变数据可见性。

## 代价、反例和退出条件

API 可接受不等于硬件执行。没有实际 cache/reload 证据，或完整 metric 不改善时保留普通路径。

## 实验矩阵

使用一个小工作集验证接口，一个接近 cache 容量的工作集验证竞争，一个完整模型窗口验证关键路径。每轮比较 warm 成本、消费者 reload 和完整 entry。

## 相邻方法边界

没有 reload 或者前置计算不足时，prefetch 不是调度问题。需要减少 streamed bytes 时转 M07/M12，需要隐藏阶段时转硬件 pipeline。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
