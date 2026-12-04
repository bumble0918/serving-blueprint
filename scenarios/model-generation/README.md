# 新模型生成

根据 `TASK_INPUT` 先实现并真机验证 PyPTO 模型，再生成定制推理服务。服务通过功能与状态验证后，按冻结负载完成性能对照和完整数据集准确率评测，最后独立部署并输出报告。

- 任务输入模板：[input_spec.yaml](input_spec.yaml)
- 任务目标与约束：[goal.md](goal.md)
- 模型生成工作流：[workflow.md](workflow.md)
