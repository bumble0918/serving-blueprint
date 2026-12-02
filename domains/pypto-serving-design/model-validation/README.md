# PyPTO 模型精度验证

本目录描述基于 PyPTO 实现模型时的精度验证方法。它关注模型组件、整网执行、状态续接和完整数据集之间的精度边界，不重复通用推理服务的 API、调度和性能设计。

模型精度验证必须把局部数值等价、模型执行正确性和数据集质量分层验收。上一层未通过时，下一层的结果只能用于定位问题，不能替代上一层的通过。

```text
冻结精度合同和独立参考
  → L1 组件与算子数值正确性
  → L2 PyPTO 整网、状态和服务执行正确性
  → L3 完整数据集质量
```

| 阶段 | 主要问题 | 典型产出 |
| --- | --- | --- |
| L1 | 算子、组件、量化和边界输入是否符合数值合同 | 输入快照、逐元素比较、离散结果比较、状态局部快照 |
| L2 | PyPTO ABI、权重、ModelRunner、DistributedWorker 和状态续接是否正确 | token 对照、层或阶段输出、状态 fingerprint、请求执行记录 |
| L3 | tokenizer、模板、采样和完整数据集结果是否符合任务合同 | 逐题预测、分母、错误清单、候选与基线分数、可比性结论 |

执行时先读取[分层验证方法](layered-precision-verification.md)，再根据模型入口读取[模型 ABI](../model-integration/model-abi.md)、[编译与装载](../model-integration/compile-and-load.md)和[ModelRunner](../model-integration/model-runner.md)。完整数据集的结果格式和脚本入口见[准确率验证](../../../validation/accuracy/README.md)。

## 身份绑定

三层证据都绑定同一份身份。至少记录模型源码和提交、权重及配置、tokenizer、PyPTO/Simpler/PTOAS/pto-isa 版本、目标设备和 rank 拓扑、输入或数据集版本、比较器、阈值和 verifier 版本。任何身份变化都要重新判断哪些层级失效。

## 证据状态

精度记录使用 `accepted`、`rejected`、`rolled-back`、`inconclusive` 和 `unfinished`。验证脚本最终报告继续使用 `passed`、`failed` 和 `partial`，并在证据中保留分层结论。
