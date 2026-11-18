# Serving Blueprint

Serving Blueprint 是面向 PyPTO Serving 的知识与流程骨架，帮助 Agent 根据模型、负载和观测证据完成生成、迁移、部署、诊断、优化、对比、升级和交付。

首版本先建立稳定的内容组织方式，具体优化卡、实现细节、模型接入说明和实验案例在后续提交中逐项补充。

## 开始阅读

1. 阅读 [架构说明](docs/architecture.md)。
2. 根据任务进入 [场景索引](docs/scenario-index.md)。
3. 阅读场景对应的诊断、优化领域、实现、工作流和验证说明。
4. 使用反馈目录记录具体尝试，并将经过整理的结果沉淀到 experiments。

## 目录

- [场景](scenarios/README.md)：从任务目标选择入口。
- [诊断](diagnostics/README.md)：记录症状、瓶颈和观测方法。
- [优化领域](domains/README.md)：存放优化卡片。
- [实现指导](implementations/README.md)：描述 PyPTO、runtime、CANN、编译和 kernel 等技术实现。
- [工作流](workflows/README.md)：串联多个步骤和目录。
- [验证](validation/README.md)：定义正确性、性能和交付验收。
- [反馈](feedback/README.md)：记录一次尝试的过程和决定。
- [案例](experiments/README.md)：保存经过整理的实际案例。

## 首版本边界

当前仓只建立 Blueprint 自身的内容骨架，不预置模型代码、权重、外部 submodule 或设备执行环境。
