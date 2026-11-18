---
id: "diag-state-maintenance"
kind: "diagnostic"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["chain-state-churn", "opt-stable-state-slots", "impl-state-layout", "opt-prefix-state-budget", "opt-buffer-lifetime", "diag-decode-idle", "exp-qwen-report"]
sources: ["references/source-registry.md#src-qwen-report", "references/source-registry.md#src-serving", "references/source-registry.md#src-playground"]
tags: ["state", "batch-churn", "copy-bytes", "itl"]
---

# 请求进出时的状态维护归因

## 分解对象

不把 KV page table、递推/卷积 state、batch row 和通信 buffer 混称“cache”。为每类状态记录 owner、有效边界、物理地址、读写者与可回收条件。
从 config 和实际 tensor 验证字节数：层/组数 × 物理元素数 × dtype 字节，再计入快照、padding 和 scratch。

## 必要观测

按 step/request 记录 admission、EOS、cancel、logical row→slot、reset、compact、gather/scatter、snapshot 和 reclaim。
分开 CPU↔Device 与 Device↔Device 搬运，记录实际字节、调用次数、等待与耗时；“已设备化”不等于“没有搬运”。
比较有/无 churn 的同模型图；记录 state maintenance、设备有效计算、TTFT、ITL 分位数、内存峰值和错误。

## 判别树

1. **整状态经过 CPU**：先定位不必要 readback/上传，比较设备清零或设备重排；这是与稳定槽位不同的候选。
2. **已设备搬运但仍复制大状态**：检查只是为了紧凑 row 而 compact，考虑稳定物理槽位与寻址映射。
3. **仅初始化清零重**：检查 lazy/按需清零的可行性，但必须证明 kernel 不读旧区；不能只降低初始化计数。
4. **搬运少、维护时间高**：查分配、锁、同步、临时 buffer、slot 等待和 Python 数据结构。
5. **kernel 间接寻址昂贵**：量化固定槽位的访问模式，必要时只复制小 metadata/活动索引，或保留重排 fallback。

## 成本模型与反例

收益近似为省去的状态搬运/等待 − 新映射、间接访问和额外内存成本；以实际事件频率加权。
稳定满 batch 的平均模型时间不能说明 churn 收益；只测高 churn 又可能掩盖稳态退化。
prefix snapshot 是可共享版本状态，不等同于活动请求的可变 slot，必须单独管理。

## 输出

给出每请求状态字节、churn 强度、维护路径、暴露时间及可消除上限。确认当前 reference 已做哪些优化，再提出单一候选。
历史案例 提供线索，不能把原始实现的缺陷直接归于当前优化 release。
