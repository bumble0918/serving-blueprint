# 场景

本仓库收敛为 3 个核心正交 `schema: 2` 场景，每个场景目录包含独立的 `input_spec.yaml`、`goal.md` 和 `workflow.md`：

- [model-incubation](model-incubation/goal.md) — 独立孵化（从零生成、已有 PyPTO 模型适配或后端迁移，`standalone_artifact` / 默认 `flexible`）。
- [model-integration](model-integration/goal.md) — 主仓直通集成（接入 `pypto-serving`，默认 `pypto_serving_integrated`；可选 `graduation_compare` 毕业等价对比模式）。
- [serving-optimization](serving-optimization/goal.md) — 已有服务性能与资源优化（支持 `standalone_artifact` 或 `pypto_serving_integrated`）。

## 场景准入原则

仅当同时满足以下两条时，才在 `scenarios/` 下设立独立场景目录（含 `input_spec.yaml`、`goal.md`、`workflow.md`）：

1. **有独立的任务目标与机器验收契约**（不是已有契约复制 90% 再加一两个可选参数）；
2. **有真实高频的执行需求**（低频里程碑动作、单步校验动作或排障动作不单独占顶层场景目录）。

## 标准栈升级回归用法（`compatibility-upgrade`）

CANN、PyPTO 或运行时栈升级回归高频出现，但完全复用原模型任务契约，不另建独立场景目录：

1. 复用原模型的冻结 `input_spec.yaml`（复制至仓库外，保持负载矩阵、精度门槛与 `performance.max_slowdown` 不变）；
2. 仅更新 `deployment.pypto_env_script`（以及可选的 `environment` / `pypto_revision` 栈版本记录）指向新环境；
3. 按原目标场景（`model-incubation` 或 `model-integration`）重跑受影响验收并调用 `python3 -m validation.release_gate` 完成回归判定。

## 历史入口归口

| 原任务类型 | 现行入口 | 依据 |
| --- | --- | --- |
| 模型从零生成 / 已有 PyPTO 模型适配 / `backend-migration` | [model-incubation](model-incubation/workflow.md) | 黑盒验收契约与独立孵化一致 |
| 毕业等价对比（`graduation_compare` 模式） | [model-integration](model-integration/workflow.md)（可选 `graduation_compare` 模式） | 低频里程碑且契约高度重合；`validation/targets.py` 与 `release_gate.py` 能力完整保留 |
| `compatibility-upgrade`（栈升级回归） | 上方「标准栈升级回归用法」 | 复用原模型冻结 `input_spec.yaml` + 新 `pypto_env_script` 重跑 `release_gate` |
| `existing-deployment` / `delivery-regression` | 对应目标场景 + `python3 -m validation.release_gate` | 属于任务终审校验动作，非独立任务类型 |
| `reference-comparison` | [serving-optimization](serving-optimization/workflow.md) + `compare_performance.py` | 属于性能/精度对比原语 |
| `runtime-diagnosis` | [methodology/diagnostics/](../methodology/diagnostics/symptom-routing-tree.md) | 属于排障路由（可选引导参考），非交付契约 |
