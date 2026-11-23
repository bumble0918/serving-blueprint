---
id: "val-accuracy-evaluation"
kind: "validation"
status: "complete"
evidence_level: "source-reviewed"
related: ["diag-accuracy-state", "diag-serving-benchmark", "wf-pypto-optimization"]
tags: ["aisbench", "accuracy", "smoke", "dataset", "state"]
---

# Serving 正确性和数据集评测

## 阶段

先完成编译/加载、状态检查、普通和流式短生成，再执行任务指定的性能阶段。性能通过后按合同执行固定子集和完整数据集。其他任务可以选择不同顺序，但必须在任务输入中冻结。

## 短生成

记录 prompt ID、generated ID/text、finish reason、EOS、usage、语言可读性、state continuation、batch、chunk、prefix 和 speculative 行为。短生成是 smoke test，不能替代完整准确率。

## 数据集

冻结数据集版本、split、sample IDs、template、few-shot、thinking mode、sampling、EOS、max output、完成数、分母、评分器和阈值。保留 raw prediction、gold/prediction pair、per-question result、summary、错误和截断。

## 状态和候选身份

候选 source、runtime、weight、config、tokenizer 或 verifier 改变后复用权限重新判断。精度修复要重跑受影响的 state、短生成和性能。旧 artifact score 不能替代新制品的评测。
