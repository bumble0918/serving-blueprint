# Graduation 工作流

适用于专仓孵化模型毕业合入 `pypto-serving` 后的同契约等价验收（`target.type: graduation_compare`）。

## 1. 预检与双身份冻结

1. 复制 `input_spec.yaml` 到仓库外填写，填好 `target.model_family` 与 `target.graduation_thresholds`，通过 `TASK_INPUT` 传入并运行预检：
   ```bash
   python3 -m validation.preflight --spec "$TASK_INPUT" --repo "$TARGET_REPO" --base-ref "$BASE_REF"
   ```
2. 冻结两端身份：
   - **基线（`--package` + `--graduation-baseline`）**：已通过孵化的独立服务制品目录，以及包含 `{identity, accuracy, performance}` 的基线证据 JSON（其中 `identity` 须匹配 `spec_sha256`、`package_sha256` 与可选 `pypto_revision`）。
   - **候选（`--target-descriptor`）**：绑定主仓 `source_revisions` 与 `model_family` 的描述符 JSON。

## 2. 集成候选服务与回归验证

1. 在相同模型权重、拓扑与配置下验证主仓集成候选（[Serving 特性验证](../../validation/serving/README.md)）：
   ```bash
   python3 -m validation.serving.run_serving_validation \
     --spec "$TASK_INPUT" \
     --service-root "$TARGET_REPO" \
     --baseline-package "$BASELINE_PACKAGE" \
     --target-descriptor "$EVIDENCE_DIR/target-descriptor.json" \
     --manifest "$EVIDENCE_DIR/serving_manifest.yaml" \
     --behavior-evidence "$EVIDENCE_DIR/serving-behavior.json" \
     --output "$EVIDENCE_DIR/serving-validation.json"
   ```
2. 在关闭诊断插桩（`profiling_enabled: false`）的条件下，用同一负载矩阵运行候选 clean A/B 性能测量与完整 split 精度评测。`release_gate.py` 将分别执行两组对照：`--performance` 对照 `performance.baseline`（按 `performance.max_slowdown` 校验），`--graduation-baseline` 对照孵化独立包基线（确认 `workload_sha256` 一致，按 `target.graduation_thresholds.max_slowdown` 与 `max_accuracy_drop_percent` 校验）。

## 3. 毕业终审门禁

运行统一终审门禁（输出须位于基线包、服务目录与所有输入之外）：
```bash
python3 -m validation.release_gate \
  --spec "$TASK_INPUT" \
  --package "$BASELINE_PACKAGE" \
  --target-descriptor "$EVIDENCE_DIR/target-descriptor.json" \
  --graduation-baseline "$EVIDENCE_DIR/graduation-baseline.json" \
  --serving "$EVIDENCE_DIR/serving-validation.json" \
  --performance "$EVIDENCE_DIR/performance.json" \
  --accuracy "$EVIDENCE_DIR/accuracy.json" \
  --output "$EVIDENCE_DIR/release-gate.json"
```
`graduation_compare` 模式下允许省略 `--replay`，此时终审报告会在 `unverified_boundaries` 中记录 `isolated_replay_not_provided`；需要完整隔离重放验证时必须追加 `--replay`。若任一性能点或精度项超出门槛，保留失败证据并转入[Serving 优化工作流](../serving-optimization/workflow.md)或按[分层精度验证](../../domains/pypto-serving-design/model-validation/layered-precision-verification.md)排查退化原因，修复后重跑受影响验收。
