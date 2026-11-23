---
id: "opt-operator-integration-and-fallback"
kind: "optimization"
status: "complete"
evidence_level: "source-reviewed"
reviewed_on: "2026-11-20"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels"]
tags: ['kernels', 'dispatch', 'abi', 'fallback', 'serving']
---

# 算子接入、能力分派和 Fallback

## 适用条件

多个 PyPTO、extern 或 reference 实现按 shape、dtype、layout、target、workspace、状态 ABI 选择时使用。

## 需要观察的事实

为每个实现登记语义、架构、dtype/量化、logical/physical shape、stride/alignment、valid extent、workspace、alias、读写方向、同步、source/build identity 和 correctness status。

## 候选动作和实验设计

按真实 model/batch/cache metadata 生成 capability key，显式匹配少量 shape 范围。转换 layout、pack、workspace、bind 和 fallback 成本全部进入完整 metric。未匹配时使用已验证 fallback 或明确拒绝。

## 正确性和状态验证

覆盖边界 shape、non-contiguous stride、tail、空/最大 shape、错误 dtype、alias input/output、cache reuse、取消、失败和并发路由。分别验证 route predicate、实际命中、输出、状态和清理。

## 代价、反例和退出条件

源码存在、编译通过或单 kernel 正确都不能证明 runner 命中。命中率、fallback、转换和完整 serving 指标一起决定。

## 实验矩阵

为每个实现建立能力表，覆盖命中、fallback、边界拒绝、转换、workspace、错误和取消。用真实请求矩阵统计命中率和完整服务成本。

## 相邻方法边界

M25 负责接入和选择，具体算术/布局/缓存机制转对应 domain card。分派表不能掩盖单一实现的 correctness 或 ABI 问题。

## 验收记录

记录源码、编译器和 runtime 身份，完整输入和状态，受影响 case，原始 trace 或生成代码，baseline/candidate 原始样本，统计量，资源峰值，失败和未覆盖范围。当前卡片的内容已整理完成，具体设备收益仍由任务在冻结合同下验证。
