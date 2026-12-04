# 已有模型适配

当目标模型已经存在经过验证或优化的 PyPTO 整网实现时，进入本场景。按 [input_spec.yaml](input_spec.yaml) 准备匹配的 CANN 与 PyPTO 软件栈，直接复用已有 PyPTO 模型主体，在严格的 12 文件交付白名单内补齐端到端服务层，完成服务合同与真机生成正确性验证并输出离线中文 HTML 报告。

- 任务输入模板：[input_spec.yaml](input_spec.yaml)
- 任务目标与约束：[goal.md](goal.md)
- 执行工作流：[workflow.md](workflow.md)
