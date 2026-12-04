# Serving Blueprint

Serving Blueprint 是面向 PyPTO Serving 生成、适配、迁移、部署、诊断、优化、对比、升级和交付的 Task、知识和证据仓库。

## Agent 入口

Agent 先读取根目录的 `workflow.md` 与 `AGENTS.md`，按主工作流选择场景后，再读取对应场景目录下的 `input_spec.yaml`、`goal.md` 和 `workflow.md`，以及当前阶段需要的领域知识、参考实现和验证资料。

## Task 输入

各核心端到端场景分别在 `scenarios/<scenario>/input_spec.yaml` 维护独立的输入模板（如 `scenarios/model-adaption/input_spec.yaml`、`scenarios/model-generation/input_spec.yaml`、`scenarios/serving-optimization/input_spec.yaml`）。将对应场景的 `input_spec.yaml` 复制到仓库外，填写真实模型、权重、tokenizer、runtime、设备和交付信息，并通过 `TASK_INPUT` 指定这份输入。相对路径以输入 YAML 所在目录为准。

```bash
cp -i scenarios/model-adaption/input_spec.yaml ../task-input.yaml
export TASK_INPUT="$PWD/../task-input.yaml"
```

模型权重、CANN/PyPTO 源码和运行环境由输入 YAML 指定，保存在仓库外部。

## 目录

- `workflow.md` 引导 Agent 选择并读取对应的场景入口。
- `scenarios/` 按任务目标提供场景说明、`input_spec.yaml`、`goal.md` 与具体 `workflow.md`。
- `diagnostics/` 把现象转换为可验证的瓶颈假设。
- `domains/` 保存通用 serving 设计、PyPTO 执行设计和模型架构知识。
- `skills/` 保存 PyPTO serving 与 kernel 优化的操作技能。
- 外部引擎源码和其他只读参考实现由任务输入指定的外部路径提供，Blueprint 只保存引用约定。
- `validation/` 保存正确性、性能、profiling 和交付检查，Serving Benchmark 资料位于 `validation/performance/serving-benchmark/`。
- `scripts/` 保存全仓库共享的证据摘要、trace 处理和渲染辅助脚本。
- `feedback/` 保存单次尝试过程。
- `experiments/` 保存经过审阅的可复用经验。

## 内容和证据规则

每个方法说明适用条件、输入、动作、代价、验证和证据边界。失败、无收益、不适用和未完成的尝试都可以保存。历史结果不能直接升级为通用结论，设备验证必须绑定实际模型、负载、runtime 和设备。
