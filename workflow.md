# Serving Blueprint 主工作流

Agent 根据任务目标和 `TASK_INPUT` 选择场景，读取对应场景目录中的 `input_spec.yaml`、`goal.md`（如适用）和 `workflow.md`。下表路径相对于 Serving Blueprint 仓库根目录。

## 场景选择

| 目标 | 场景入口 | 工作流 |
| --- | --- | --- |
| 生成新的 PyPTO 服务（`generate`） | `scenarios/model-generation/{input_spec.yaml,goal.md}` | `scenarios/model-generation/workflow.md` |
| 基于已有 PyPTO 模型适配生成服务（`model-adaption`） | `scenarios/model-adaption/{input_spec.yaml,goal.md}` | `scenarios/model-adaption/workflow.md` |
| 优化已有 PyPTO Serving（`optimize`） | `scenarios/serving-optimization/{input_spec.yaml,goal.md}` | `scenarios/serving-optimization/workflow.md` |
| 从已有后端迁移 | `scenarios/backend-migration/README.md` | `scenarios/backend-migration/workflow.md` |
| 启动和检查已有服务 | `scenarios/existing-deployment/README.md` | `scenarios/existing-deployment/workflow.md` |
| 诊断启动、精度、性能或资源问题 | `scenarios/runtime-diagnosis/README.md` | `scenarios/runtime-diagnosis/workflow.md` |
| 升级 PyPTO、CANN、Torch 或硬件环境 | `scenarios/compatibility-upgrade/README.md` | `scenarios/compatibility-upgrade/workflow.md` |
| 对比 vLLM-Ascend 或 SGLang | `scenarios/reference-comparison/README.md` | `scenarios/reference-comparison/workflow.md` |
| 交付和回归 | `scenarios/delivery-regression/README.md` | `scenarios/delivery-regression/workflow.md` |

核心端到端场景（`model-generation`、`model-adaption`、`serving-optimization`）各自维护独立的 `input_spec.yaml`、`goal.md` 和 `workflow.md`；迁移、部署、诊断、兼容性升级、对比和交付按当前目标进入对应场景目录。
