# Serving Blueprint 使用规则

先读根目录 `workflow.md`、`README.md`、`docs/getting-started.md` 和 `docs/architecture.md`，按目标选择具体场景后，再读取对应 `scenarios/<scenario>/` 下的 `input_spec.yaml`、`goal.md`（如有）和 `workflow.md`。

场景用于选择任务入口并定义各自输入与目标；diagnostics 用于整理观测和瓶颈；domains 用于存放优化卡；implementations 用于描述技术实现；workflows 用于串联步骤；validation 用于定义验收；feedback 用于记录单次尝试；experiments 用于沉淀经过整理的案例。

根目录 `workflow.md` 引导 Agent 选择对应的场景工作流。按场景工作流读取诊断、领域知识、实现、验证和反馈资料。新增指导时说明适用条件、证据要求和适用范围。
