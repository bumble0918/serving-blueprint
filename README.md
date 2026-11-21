# Serving Blueprint

Serving Blueprint 是面向 PyPTO Serving 的知识与流程骨架，帮助 Agent 根据模型、负载和观测证据完成生成、迁移、部署、诊断、优化、对比、升级和交付。

仓库根目录的 `SKILL.md` 是统一 Agent 入口。它通过场景、诊断、优化领域、实现指导、工作流和验证规则路由任务。具体优化卡、实现细节、模型接入说明和实验案例按对应目录维护。

## 开始阅读

1. 读取根目录 [SKILL.md](SKILL.md) 和本文件。
2. 阅读 [架构说明](docs/architecture.md)。
3. 根据任务进入 [场景索引](docs/scenario-index.md)。
4. 阅读场景对应的诊断、优化领域、实现、工作流和验证说明。
5. 使用反馈目录记录具体尝试，并将经过整理的结果沉淀到 experiments。

Serving 性能测评属于已有代码优化场景的 benchmark 子路径，从 [Serving Benchmark 诊断](diagnostics/serving-benchmark.md) 和 [Serving Benchmark 工作流](workflows/serving-benchmark.md) 开始；按五个阶段读取 `references/serving-benchmark/` 中的对应资料。

## 目录

- [场景](scenarios/README.md)：从任务目标选择入口。
- [诊断](diagnostics/README.md)：记录症状、瓶颈和观测方法。
- [优化领域](domains/README.md)：存放优化卡片。
- [实现指导](implementations/README.md)：描述 PyPTO、runtime、CANN、编译和 kernel 等技术实现。
- [工作流](workflows/README.md)：串联多个步骤和目录。
- [Serving Benchmark 工作流](workflows/serving-benchmark.md)：组织固定长度验证、AgentX 轨迹测评、分析和验收。
- [验证](validation/README.md)：定义正确性、性能和交付验收。
- [反馈](feedback/README.md)：记录一次尝试的过程和决定。
- [案例](experiments/README.md)：保存经过整理的实际案例。
- [Skill 资源](references/measurement-and-profiling.md)：提供 Agent 按需读取的方法资料。

## 首版本边界

当前仓提供 Agent 路由、领域知识、流程和证据工具，不预置模型代码、权重、外部 submodule 或设备执行环境。
