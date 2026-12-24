# Model Integration 任务目标

根据包外 `TASK_INPUT`（由 [input_spec.yaml](input_spec.yaml) 复制填写），将目标模型直接接入 `pypto-serving` 等共享服务底座（`target.type: pypto_serving_integrated`），并通过黑盒服务契约、性能与精度终审验收。

开始前先读取根目录 [AGENTS.md](../../AGENTS.md)、本场景 [input_spec.yaml](input_spec.yaml)、[workflow.md](workflow.md) 以及目标仓库自身的 `AGENTS.md`。

## 核心约束

1. **零反向耦合与目录自由**：本仓库不规定目标业务仓的内部目录布局、基类或私有实现；具体接入约定以目标仓主干与自身 `AGENTS.md` 为准。
2. **可信身份绑定**：使用目标描述符 JSON（`--target-descriptor`）记录 `source_revisions`（各组件名 → 40 位小写十六进制 commit SHA）和与 spec 一致的 `model_family`；所有验收报告必须绑定同一 `identity`。
3. **黑盒优先**：默认 `check_cli_flags: false`，兼容单进程与多角色部署（如 1P1D / Router），直接验收对外 HTTP/SSE/Metrics 协议、行为证据、性能与精度。仅单进程入口按需显式开启 `check_cli_flags: true`。
4. **只读边界与诚实终审**：不修改 `TASK_INPUT`、基线、数据集、`contracts/`、`scripts/` 或 `validation/`；未提供 `--replay` 或未配置某项合同时，终审结果必须在 `unverified_boundaries` 中如实披露。
5. **性能与精度红线**：配置了性能/精度合同时，正式性能须关闭诊断插桩执行 clean A/B 并逐点满足 `performance.max_slowdown` 与已填 SLO；精度须覆盖完整 split 并达到 `accuracy.score_threshold_percent`。

## 预期产物

- 目标仓代码变更（由目标仓自身单测与 CI 保障内部契约）。
- 外部 `--target-descriptor` JSON 与全套包外验收证据。
- 统一终审报告（由 `python3 -m validation.release_gate` 生成）。
