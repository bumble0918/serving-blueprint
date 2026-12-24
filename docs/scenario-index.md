# 场景索引

全部核心场景均采用 `schema: 2` 契约，各自包含 `input_spec.yaml`、`goal.md` 与 `workflow.md`：

| 场景 | 目标与模板 | 工作流 | 目标类型 (`target.type`) |
| --- | --- | --- | --- |
| 模型孵化（生成 / 适配） | [goal.md](../scenarios/model-incubation/goal.md) · [input_spec.yaml](../scenarios/model-incubation/input_spec.yaml) | [workflow.md](../scenarios/model-incubation/workflow.md) | `standalone_artifact`（默认 `flexible`） |
| 主仓直通集成 | [goal.md](../scenarios/model-integration/goal.md) · [input_spec.yaml](../scenarios/model-integration/input_spec.yaml) | [workflow.md](../scenarios/model-integration/workflow.md) | `pypto_serving_integrated` |
| 毕业等价对比 | [goal.md](../scenarios/graduation/goal.md) · [input_spec.yaml](../scenarios/graduation/input_spec.yaml) | [workflow.md](../scenarios/graduation/workflow.md) | `graduation_compare` |
| Serving 性能优化 | [goal.md](../scenarios/serving-optimization/goal.md) · [input_spec.yaml](../scenarios/serving-optimization/input_spec.yaml) | [workflow.md](../scenarios/serving-optimization/workflow.md) | `standalone_artifact`（可切 `pypto_serving_integrated`） |

历史细粒度入口（后端迁移、部署验证、运行诊断、版本升级、参考对比、交付回归）的归口映射见 [scenarios/README.md](../scenarios/README.md)。
