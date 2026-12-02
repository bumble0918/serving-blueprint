# Serving Blueprint

Serving Blueprint 是面向 PyPTO Serving 生成、迁移、部署、诊断、优化、对比、升级和交付的 Task、知识和证据仓库。

## Agent 入口

Agent 先读取根目录的 `workflow.md`、`goal.md` 和 `serving_spec.yaml`，再按主工作流选择场景，读取当前阶段需要的领域知识、参考实现和验证资料。

## Task 输入

在仓库根目录将 `serving_spec.yaml` 复制到仓库外，填写真实模型、权重、tokenizer、runtime、设备和交付信息，并通过 `TASK_INPUT` 指定这份输入。

生成新服务时将 `task.mode` 设为 `generate`，优化已有服务时设为 `optimize`，并在 `existing_service` 填写源码目录、版本及启动 argv。相对路径以输入 YAML 所在目录为准。

```bash
cp -i serving_spec.yaml ../serving-task-input.yaml
export TASK_INPUT="$PWD/../serving-task-input.yaml"
```

模型权重和运行环境由输入 YAML 指定，保存在仓库外部。

## 目录

- `workflow.md` 引导 Agent 选择并读取对应的场景工作流。
- `scenarios/` 按任务目标提供具体 workflow。
- `diagnostics/` 把现象转换为可验证的瓶颈假设。
- `domains/` 保存通用 serving 设计、PyPTO 执行设计和模型架构知识。
- `skills/` 保存 PyPTO serving 与 kernel 优化的操作技能。
- 外部引擎源码和其他只读参考实现由任务输入指定的外部路径提供，Blueprint 只保存引用约定。
- `validation/` 保存输入、正确性、性能、profiling 和交付检查，Serving Benchmark 资料位于 `validation/performance/serving-benchmark/`。
- `scripts/` 保存全仓库共享的输入预检、trace 处理、证据比较和交付辅助脚本。
- `feedback/` 保存单次尝试过程。
- `experiments/` 保存经过审阅的可复用经验。

## 内容和证据规则

每个方法说明适用条件、输入、动作、代价、验证和证据边界。失败、无收益、不适用和未完成的尝试都可以保存。历史结果不能直接升级为通用结论，设备验证必须绑定实际模型、负载、runtime 和设备。
