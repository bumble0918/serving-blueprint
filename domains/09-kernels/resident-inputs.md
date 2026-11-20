---
id: "opt-resident-inputs"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'resident', 'h2d', 'binding']
---

# Resident Inputs

## 适用条件

任务 metric 包含 preparation、binding 或 invocation latency，且不变 weights/inputs 被反复上传时使用。device-only metric 单独标记 invocation 诊断。

## 需要观察的事实

区分 immutable weight、dynamic input、metadata、KV/recurrent state，记录 bytes、copy frequency、owner、generation、invalidate 和完成边界。

## 候选动作和实验设计

比较每次上传、process-lifetime resident、request-lifetime resident 和形状变化时的重绑定。保留 read-only weight、动态 scale、权重更新、rank shard 和取消的正确失效路径。

## 正确性和状态验证

覆盖 cold/warm、checkpoint/config 变化、shape bucket、rank、cache、失败、取消、进程重启和 worker rebuild。检查所有最后 consumer 完成后才 free。

## 代价、反例和退出条件

HBM 占用、启动成本或状态污染超出合同时回退。device kernel 计时没有覆盖上传时，不写成 kernel speedup。

## 实验矩阵

比较 cold upload、重复 upload、resident warm、权重更新、shape 变化和进程重启。分别报告 H2D、binding、HBM、device entry 和服务请求时间。

## 相邻方法边界

M21 优化输入 lifetime。M12/M13 处理 cache population，domains/05-memory 处理容量，服务状态不应通过 resident input 偷渡。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
