# 领域知识

Agent 先从场景 workflow 选择知识域，再读取其中的主题文件和验证方法。PyPTO 算子优化方法可从 [Kernel 优化技能](../skills/opt-pypto-kernel/SKILL.md) 进入。

- `serving-system-design/` 保存 LLM 推理系统的通用设计方法，包括测量、API、调度、内存和交付。
- `pypto-serving-design/` 保存 PyPTO 模型 ABI、编译装载、ModelRunner、DistributedWorker 同步与异步执行，以及 PyPTO serving profile 方法。
- `model-specific/` 按 Embedding、Attention、FFN 和 Draft 组织模型架构，说明如何从 checkpoint 整理逐层组件和跨步状态。

每个知识条目说明适用条件、前置观测、候选动作、代价、反例、正确性验证、性能验证和证据范围。内容完整度与设备验证状态分别记录。
