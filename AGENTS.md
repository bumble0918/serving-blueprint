# Serving Blueprint 使用规则

先读根目录 `SKILL.md`、README.md、docs/getting-started.md 和 docs/architecture.md，再按具体场景进入 scenarios。

场景用于选择任务入口；diagnostics 用于整理观测和瓶颈；domains 用于存放优化卡；implementations 用于描述技术实现；workflows 用于串联步骤；validation 用于定义验收；feedback 用于记录单次尝试；experiments 用于沉淀经过整理的案例。

根目录 `SKILL.md` 是 Agent 的统一入口，负责路由到场景、诊断、优化领域、实现、工作流和验证资料。新增指导时保持条件、证据要求和适用范围，不能把案例结果直接推广为通用结论。
