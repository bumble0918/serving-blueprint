# 准确率验证

读取 `TASK_INPUT.accuracy` 的数据集、split、max output、并发和门槛。模型精度先按 [PyPTO 模型精度验证](../../domains/pypto-serving-design/model-validation/README.md) 完成组件和整网检查，再保留完整 split 的逐题结果、有效分母、错误、截断、summary 和最终制品身份。性能达标后直接运行完整 split。

按 AISBench 输出生成 JSON，填写任务的 `dataset_config`、`split`、实际 `dataset_revision`、从完整 split 枚举得到的 `expected_samples`、逐题评分记录得到的 `scored_samples`、`request_errors` 和数值型 `accuracy_score_percent`。使用最终候选的 `identity`，保留数据集样本清单、预测和评分日志供复核。[AISBench 操作步骤](../../skills/opt-pypto-serving/ais-bench-eval/SKILL.md) · [制品身份](../delivery/README.md)

正式 serving 数据集验收推荐 [AISBench](https://github.com/AISBench/benchmark)。开发阶段的固定小子集或自定义数据集回归可使用 [EvalScope](https://github.com/modelscope/evalscope)，通过 OpenAI-compatible API 调用服务。优先复用模型或数据集官方评测程序；工具只是执行器，不是本验证合同的硬依赖。记录工具版本、配置和运行参数，保持模板、sampling、评分器和数据集协议一致。

校准用例只用于确认 tokenizer、模板、停止条件和评分器。它不能代替完整 split 的精度门禁。模型源码、权重、tokenizer、runtime、数据集或 verifier 发生变化时，重新运行受影响的分层验证。

~~~bash
python -m validation.accuracy.run_accuracy \
  --summary "$EVIDENCE_DIR/accuracy.json" --spec "$TASK_INPUT"
~~~
