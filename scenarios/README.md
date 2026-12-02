# 场景

场景按用户任务组织 Blueprint 的入口。每个场景 README 说明目标、典型输入、预期输出以及后续关联目录。

核心端到端场景（`model-generation`、`model-adaption`、`serving-optimization`）各自在场景目录内维护独立的 `input_spec.yaml`、`goal.md` 和 `workflow.md`。其他辅助场景维护 `README.md` 与 `workflow.md`，按需共享诊断、优化卡、实现指导和验证流程。
