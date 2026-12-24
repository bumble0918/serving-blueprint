# Model Integration 任务目标

根据包外 `TASK_INPUT`（由 [input_spec.yaml](input_spec.yaml) 复制填写），将目标模型直接接入 `pypto-serving` 等共享服务底座（默认 `target.type: pypto_serving_integrated`），并通过黑盒服务契约、性能与精度终审验收。已完成专仓孵化的模型毕业合入时，可在同一场景下切换为可选 `target.type: graduation_compare` 模式，与独立基线包执行同契约等价性验收。

开始前先读取根目录 [AGENTS.md](../../AGENTS.md)、本场景 [input_spec.yaml](input_spec.yaml)、[workflow.md](workflow.md) 以及目标仓库自身的 `AGENTS.md`。

## 核心约束

1. **零反向耦合与目录自由**：本仓库不规定目标业务仓的内部目录布局、基类或私有实现；具体接入约定以目标仓主干与自身 `AGENTS.md` 为准。
2. **可信身份绑定**：使用目标描述符 JSON（`--target-descriptor`）记录 `source_revisions`（各组件名 → 40 位小写十六进制 commit SHA）和与 spec 一致的 `model_family`；所有验收报告必须绑定同一 `identity`。
3. **黑盒优先**：默认 `check_cli_flags: false`，兼容单进程与多角色部署（如 1P1D / Router），直接验收对外 HTTP/SSE/Metrics 协议、行为证据、性能与精度。仅单进程入口按需显式开启 `check_cli_flags: true`。
4. **只读边界与诚实终审**：不修改 `TASK_INPUT`、基线、数据集、`contracts/`、`scripts/` 或 `validation/`；未提供 `--replay` 或未配置某项合同时，终审结果必须在 `unverified_boundaries` 中如实披露。
5. **性能与精度红线**：配置了性能/精度合同时，正式性能须关闭诊断插桩执行 clean A/B 并逐点满足 `performance.max_slowdown` 与已填 SLO；精度须覆盖完整 split 并达到 `accuracy.score_threshold_percent`。

## 可选毕业等价对比模式（`graduation_compare`）

当任务为“专仓孵化独立服务包毕业合入 `pypto-serving`”时，将 `target.type` 切换为 `graduation_compare`（见 [input_spec.yaml](input_spec.yaml) 注释块与 [workflow.md](workflow.md) 第 5 节），除上述约束外还须满足：

1. **双身份绑定且互不污染**：`baseline` 绑定独立包摘要（`--package` / `--baseline-package`，默认 `flexible`），`candidate` 绑定集成目标描述符（`--target-descriptor`，含 `source_revisions` 与 `model_family`）。候选修订不得覆盖或篡改基线身份。
2. **同契约公平对照**：基线与候选必须使用相同的 `TASK_INPUT`、模型权重、负载矩阵（`workload_sha256` 一致）、设备拓扑与统计口径；正式性能证据双方均须 `profiling_enabled: false`。
3. **双基线性能矩阵与精度门槛**：`release_gate.py` 强制执行两组独立对照：
   - `--performance`：候选相对外部参考 `performance.baseline`（如 `vllm-ascend`）按 `performance.max_slowdown` 校验；
   - `--graduation-baseline`：候选相对孵化阶段独立包基线单独校验（同 `workload_sha256`、`profiling_enabled: false`），对比负载矩阵中全部性能点与统计量（`latency_statistics` 与已启用的吞吐 SLO），不得退化超过 `target.graduation_thresholds.max_slowdown`（`< 1.0` 表示强制提速）；完整数据集精度退化不得超过 `target.graduation_thresholds.max_accuracy_drop_percent`。
4. **`--replay` 省略语义与诚实披露**：`graduation_compare` 模式下 `release_gate.py` 允许省略 `--replay`（此时在 `unverified_boundaries` 记录 `isolated_replay_not_provided`），需要完整隔离重放验证时必须传入 `--replay`；基线证据缺失时不得绕过校验或宣称毕业通过。

## 预期产物

- 目标仓代码变更（由目标仓自身单测与 CI 保障内部契约）。
- 外部 `--target-descriptor` JSON 与全套包外验收证据。
- 统一终审报告（由 `python3 -m validation.release_gate` 生成）。
- `graduation_compare` 模式下额外产出：已认证的独立基线包、`--graduation-baseline` JSON（含绑定基线 `identity` 的 `accuracy` 和/或 `performance` 证据），以及终审报告中的逐项 `graduation.checks` 对比结果。
