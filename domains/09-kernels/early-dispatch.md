---
id: "opt-early-dispatch"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'early-dispatch', 'staging', 'fin']
---

# Early Dispatch

## 适用条件

consumer handoff gap 明显，runtime 支持在 producer 完成全部 FIN 前解析必要 metadata 并提前 staging 时使用。不能把普通等待直接改成 speculative wait。

## 需要观察的事实

以同一 rank、device、epoch、semantic occurrence 捕获 producer FIN、consumer ready、dispatch、start 和 compatible core occupancy。列出 consumer 真正需要的字段以及每个字段的可见时刻。

## 候选动作和实验设计

只提前 metadata、descriptor 或不依赖 future payload 的 staging，保留 consumer 对 payload 的真实 wait。比较原路径、提前 staging、提前 staging 加不同 worker cap，记录 dispatch gap、actual overlap、wait、resource 和 complete entry。

## 正确性和状态验证

覆盖 producer 慢/快、payload 未写完、多个 consumer、跨 epoch、重复调用、timeout、异常和取消。检查提前路径不会读取旧 generation，也不会跳过最终 acknowledgement。

## 代价、反例和退出条件

没有 runtime 支持、dispatch 实际未提前或完整 metric 不改善时回退。时间戳相近和 phase counter 不能单独证明 early dispatch。

## 实验矩阵

选择一个 producer/consumer occurrence，比较普通 dispatch、metadata 提前和不同 payload readiness。用同一 epoch 和同一 rank 检查 dispatch 是否真正提前。

## 相邻方法边界

如果 consumer 仍等 payload，M15 只减少 staging gap。若 producer 本身任务太多转 M04，若等待来自错误边转 M14。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
