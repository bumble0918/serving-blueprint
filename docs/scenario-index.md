# 场景索引

| 场景 | 入口 | 关注内容 |
| --- | --- | --- |
| 新模型生成 | [model-generation](../scenarios/model-generation/README.md) | 从模型描述生成 PyPTO Serving 实现（含独立 `input_spec.yaml` / `goal.md` / `workflow.md`） |
| 已有模型适配 | [model-adaption](../scenarios/model-adaption/README.md) | 检查/安装 CANN 与 PyPTO 软件栈，基于已有优化 PyPTO 模型生成端到端 Serving 交付包并验证正确性（含独立 `input_spec.yaml` / `goal.md` / `workflow.md`） |
| 已有代码优化 | [serving-optimization](../scenarios/serving-optimization/README.md) | profiling、瓶颈分析和优化迭代（含独立 `input_spec.yaml` / `goal.md` / `workflow.md`） |
| 模型或后端迁移 | [backend-migration](../scenarios/backend-migration/README.md) | 从 vLLM、HuggingFace Transformers 等后端迁移到 PyPTO |
| 已有代码部署 | [existing-deployment](../scenarios/existing-deployment/README.md) | 验证环境、启动服务和调整运行参数 |
| 运行问题诊断 | [runtime-diagnosis](../scenarios/runtime-diagnosis/README.md) | 启动失败、精度异常、性能退化和资源不足 |
| 版本和环境升级 | [compatibility-upgrade](../scenarios/compatibility-upgrade/README.md) | PyPTO 全栈、CANN、Torch 或硬件升级后的兼容性验证 |
| 参考实现对比 | [reference-comparison](../scenarios/reference-comparison/README.md) | 与 vLLM-Ascend、CANN-recipes-infer、DeepInfer 或其他实现对照 |
| 交付和回归 | [delivery-regression](../scenarios/delivery-regression/README.md) | 生成可部署版本、回归已有结果和记录发布证据 |

场景是入口分类。具体优化卡按 `domains` 组织，不在每个场景下复制一套卡片。
