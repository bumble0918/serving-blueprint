# Graduation 任务目标

根据包外 `TASK_INPUT`（由 [input_spec.yaml](input_spec.yaml) 复制填写），将已完成孵化的独立服务包基线与合入 `pypto-serving` 后的集成候选置于同一契约下做等价性验收（`target.type: graduation_compare`）。

开始前先读取根目录 [AGENTS.md](../../AGENTS.md)、本场景 [input_spec.yaml](input_spec.yaml)、[workflow.md](workflow.md) 以及目标仓库自身的 `AGENTS.md`。

## 核心约束

1. **双身份绑定且互不污染**：`baseline` 绑定独立包摘要（`--package`，默认 `flexible`），`candidate` 绑定集成目标描述符（`--target-descriptor`，含 `source_revisions` 与 `model_family`）。候选修订不得覆盖或篡改基线身份。
2. **同契约公平对照**：基线与候选必须使用相同的 `TASK_INPUT`、模型权重、负载矩阵（`workload_sha256` 一致）、设备拓扑与统计口径；正式性能证据双方均须 `profiling_enabled: false`。
3. **双基线性能矩阵与精度门槛**：`release_gate.py` 强制执行两组独立对照：
   - `--performance`：候选相对外部参考 `performance.baseline`（如 `vllm-ascend`）按 `performance.max_slowdown` 校验；
   - `--graduation-baseline`：候选相对孵化阶段独立包基线单独校验（同 `workload_sha256`、`profiling_enabled: false`），直接复用 `compare_performance.summarize` 对比全部性能点与统计量（`latency_statistics` 与已启用的吞吐 SLO），不得退化超过 `target.graduation_thresholds.max_slowdown`（`< 1.0` 表示强制提速）；完整数据集精度退化不得超过 `target.graduation_thresholds.max_accuracy_drop_percent`。
4. **只读边界与诚实披露**：不修改冻结基线、权重、数据集、`TASK_INPUT`、`contracts/`、`scripts/` 或 `validation/`；`graduation_compare` 模式下 `release_gate.py` 允许省略 `--replay`（此时在 `unverified_boundaries` 记录 `isolated_replay_not_provided`），需要完整隔离重放验证时必须传入 `--replay`；基线证据缺失时不得绕过校验或宣称毕业通过。

## 预期产物

- 已认证的独立基线包及 `--graduation-baseline` JSON（含绑定基线 `identity` 的 `accuracy` 和/或 `performance` 证据）。
- 主仓集成候选的 `--target-descriptor` 与全套包外验收证据。
- 统一毕业终审报告（含逐项 `graduation.checks` 对比结果）。
