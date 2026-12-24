# Model Incubation 任务目标

根据包外 `TASK_INPUT`（由 [input_spec.yaml](input_spec.yaml) 复制填写），在独立模型目录中完成模型生成或已有 PyPTO 模型适配，产出可脱离源码仓重放的独立推理服务制品（`target.type: standalone_artifact`）。

开始前先读取根目录 [AGENTS.md](../../AGENTS.md)、本场景 [input_spec.yaml](input_spec.yaml) 和 [workflow.md](workflow.md)；按需加载对应验证器与参考文档。

## 核心约束

1. **目录结构自由，默认 `flexible`**：不强制 12 文件布局，按模型与拓扑（含多角色/1P1D/Router）自由组织目录。`flexible` 配置下仍严禁 symlink、缓存/VCS 目录（`.git`、`__pycache__`、`.pyc`、`build_output`）、外部参考引擎（`vllm`、`vllm-ascend`）以及 `-r`/`-e`/本地路径 pip 依赖。仅在兼容历史交付时显式设置 `packaging_profile: strict_12_file`。
2. **外部资产与只读边界**：模型权重、tokenizer、运行环境、设备分配、原始日志、manifest 与报告均保持在制品目录外。不修改 `TASK_INPUT`、基线源码、数据集、`contracts/`、`scripts/` 或 `validation/`。
3. **黑盒与功能口径**：按 `model.execution_mode`（`unified` 或 `separate`）、`model.execution_batch_sizes`、`deployment` 拓扑与 `features.required` 满足对外 HTTP/SSE/Metrics 与并发状态隔离契约；默认 `check_cli_flags: false`（单进程入口可显式开启）。若复用已有 PyPTO 模型（`existing_model`），优先复用已验证数值路径，仅在明确 ABI 或正确性缺口处做最小修正。
4. **诚实身份与终审验收**：所有证据绑定同一制品身份（`spec_sha256`、`package_sha256`、可选 `pypto_revision`）。`standalone_artifact` 终审必须提供无 `.git` 隔离重放（`--replay`）证据；若任务暂未配置 `workload`/`performance`/`accuracy`，结果须在 `unverified_boundaries` 中如实列出，不得冒充完整验收。
5. **性能与精度红线**：配置了性能/精度合同时，正式性能必须关闭诊断插桩做 clean A/B，逐点满足 `performance.max_slowdown` 与已填 SLO；精度必须覆盖完整数据集 split 并达到 `accuracy.score_threshold_percent`。

## 预期产物

- 独立服务制品目录（含可执行 `./run.sh` 与按需提供的 `pypto.pin`、`requirements.txt`）。
- 包外验证证据（`serving-validation.json`、隔离重放记录、以及按合同产出的性能/精度报告）。
- 统一终审报告（由 `python3 -m validation.release_gate` 生成）。
