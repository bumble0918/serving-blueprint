---
id: "opt-exact-topk"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'topk', 'selection', 'exact']
---

# Exact TopK

## 适用条件

长上下文 indexer 的 score、histogram、local selection 或 final ordering 占关键路径时使用。

## 需要观察的事实

冻结 K、score dtype、mask/sentinel、NaN、stable tie comparator、index order、invalid row 规则和 page/visible length。定义 local candidate 的充分条件和 merge 顺序。

## 候选动作和实验设计

比较原始全选择、分块 local candidate、bounded merge、exact pipeline 和按 shape fallback。记录 score work、candidate bytes、histogram、sort/merge、padding、launch 和 complete entry，不能把减少候选数量默认当 exact。

## 正确性和状态验证

覆盖 ties、重复 index、负 index、NaN、全 mask、单/多 query、短尾、不同 page、非整块和极大 history。逐项对比 score、index、stable order、mask 和 output。

## 代价、反例和退出条件

任何 tie/invalid policy 改变都需要新合同。性能收益和 exact correctness 同时满足才采用。

## 实验矩阵

固定 K 和 comparator，分别测试短 history、长 history、重复 score、tie-heavy、全 mask 和不规则 index。比较 candidate 数、merge 次数、排序时间和完整 entry。

## 相邻方法边界

M19 负责 exact selection。通用 reduction 转 M10，输入有效区过大转 M20，物理布局或 packed cache 转 M07。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
