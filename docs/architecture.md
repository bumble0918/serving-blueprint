# 架构说明

Blueprint 是一个以根 `workflow.md` 为入口的 Task 和知识仓库。它由场景、诊断、优化领域、实现指导、场景工作流、验证规则、反馈记录、案例和可复现脚本组成。它们共同描述 PyPTO Serving 与 PyPTO kernel 任务从问题理解到结果沉淀的知识链路。

workflow.md
  → scenario
  → diagnostics
  → domains
  → implementations
  → scenario workflows
  → validation
  → feedback / experiments
  → scripts / evidence

根 `workflow.md` 引导 Agent 进入场景工作流。Agent 按场景工作流读取 references、domains 和 diagnostics，并使用 scripts 处理证据。

```text
scenario
  → diagnostics
  → domains
  → implementations
  → scenario workflows
  → validation
  → feedback / experiments
```

各层职责：

- `workflow.md` 从任务目标定位对应的场景工作流。
- `scenarios` 从任务目标选择入口。
- `diagnostics` 将现象转换为可验证的瓶颈假设。
- `domains` 提供候选优化机制和适用条件。
- `implementations` 说明候选机制在具体技术栈中的落地方式。
- 各场景 `workflow.md` 组织分析、修改和回归步骤。
- `validation` 定义正确性、性能和交付证据。
- `feedback` 记录单次尝试。
- `experiments` 保存经过整理、可供复用的案例。
- `references` 汇总 PyPTO serving、kernel、profiling 和测量方法。
- `scripts` 提供 trace 合并、分析、渲染和结果比较工具。

模型和执行环境通过输入 YAML、外部运行环境和设备执行器关联。完整 Blueprint 内容保留在本仓库，运行环境、模型权重和设备作业由输入 YAML 和外部执行器提供。

Serving 性能测评的详细工具和阶段方法放在 `validation/performance/serving-benchmark/`，诊断、工作流、验证和反馈分别保留各自职责。场景入口根据用户输入选择阶段，只加载当前阶段及直接依赖，避免把工具参数、指标口径和全部优化卡一次性注入 Agent 上下文。
