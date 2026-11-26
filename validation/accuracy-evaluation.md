---
id: "val-accuracy-evaluation"
kind: "validation"
status: "complete"
evidence_level: "source-reviewed"
related: ["diag-accuracy-state", "diag-serving-benchmark", "wf-pypto-optimization"]
tags: ["aisbench", "accuracy", "smoke", "dataset", "state"]
---

# Serving 正确性和数据集评测

本页只定义 serving smoke 和数据集评测的最低合同。kernel、layer、状态和分布式数值验收按[分层精度验证指导](layered-precision-verification.md)执行；数据集分数不能替代这些门。

## 阶段

先完成编译/加载、状态检查、普通和流式短生成，再执行任务指定的性能阶段。性能通过后按合同执行固定子集和完整数据集。其他任务可以选择不同顺序，但必须在任务输入中冻结。

## 短生成

记录 prompt ID、generated ID/text、finish reason、EOS、usage、语言可读性、state continuation、batch、chunk、prefix 和 speculative 行为。短生成是 smoke test，不能替代完整准确率。

## 数据集

冻结数据集版本、split、sample IDs、template、system prompt、few-shot、thinking mode、sampling、seed、EOS/stop、max output、完成数、分母、评分器版本和官方分数的协议来源。先用固定校准子集确认 tokenizer/template/评分器，再执行冻结子集和完整数据集；候选与 baseline 必须使用同一份 manifest。保留 raw prediction、gold/prediction pair、per-question result、summary、错误和截断，并报告 candidate、baseline、official 三者的差值及可比性结论。

## 状态和候选身份

候选 source、runtime、weight、config、tokenizer 或 verifier 改变后复用权限重新判断。精度修复要重跑受影响的 state、短生成和性能。旧 artifact score 不能替代新制品的评测。
