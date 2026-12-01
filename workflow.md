# Serving Blueprint 主工作流

Agent 根据任务目标和 `TASK_INPUT` 中的输入选择场景，读取对应的 `workflow.md`。下表路径相对于 Serving Blueprint 仓库根目录。

## 场景选择

| 目标 | 工作流 |
| --- | --- |
| 生成新的 PyPTO 服务（`generate`） | `scenarios/model-generation/workflow.md` |
| 从已有后端迁移 | `scenarios/backend-migration/workflow.md` |
| 启动和检查已有服务 | `scenarios/existing-deployment/workflow.md` |
| 优化已有 PyPTO Serving（`optimize`） | `scenarios/serving-optimization/workflow.md` |
| 诊断启动、精度、性能或资源问题 | `scenarios/runtime-diagnosis/workflow.md` |
| 升级 PyPTO、CANN、Torch 或硬件环境 | `scenarios/compatibility-upgrade/workflow.md` |
| 对比 vLLM-Ascend 或 SGLang | `scenarios/reference-comparison/workflow.md` |
| 交付和回归 | `scenarios/delivery-regression/workflow.md` |

生成或优化任务使用 `task.mode` 选择 `generate` 或 `optimize`。迁移、部署、诊断、兼容性升级、对比和交付按当前目标选择对应入口。
