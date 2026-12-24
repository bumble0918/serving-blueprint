# Model Integration 工作流

适用于关键模型直接接入 `pypto-serving` 的主仓直通场景（默认 `target.type: pypto_serving_integrated`），以及专仓孵化模型毕业合入后的等价验收（可选 `target.type: graduation_compare`，见第 5 节）。具体内部实现遵循目标仓 `AGENTS.md`，本流程仅约定跨仓验收与证据口径。

## 1. 预检与目标描述符准备

1. 复制 `input_spec.yaml` 到仓库外填写，将 `target.model_family` 替换为真实模型家族标识，并通过 `TASK_INPUT` 传入；运行无卡预检与只读 Diff ACL 检查：
   ```bash
   python3 -m validation.preflight --spec "$TASK_INPUT" --repo "$TARGET_REPO" --base-ref "$BASE_REF"
   ```
2. 准备目标描述符 JSON（`$EVIDENCE_DIR/target-descriptor.json`），绑定实际被测组件源码 commit：
   ```json
   {
     "model_family": "<model-family>",
     "source_revisions": {
       "pypto-serving": "<40-char-commit>",
       "pypto-lib": "<40-char-commit>"
     }
   }
   ```

## 2. 接入与快速自检

1. 在目标仓按其自身架构约定完成模型注册、权重装配、KV/状态生命周期与服务入口接入，并先跑通目标仓自身单测。
2. 迭代期优先运行廉价快检：静态 manifest 校验（`--static-only`）、单卡/最小拓扑短生成与受影响状态回归；精度偏差按[分层精度验证](../../domains/pypto-serving-design/model-validation/layered-precision-verification.md)定位。
3. 失败假设可记录到 `python3 -m validation.negative_boundaries record` 跨会话复用。

## 3. 服务、性能与精度验证

1. 准备包外 `serving_manifest.yaml` 与定向行为证据（含 `chat-output-budget` 的 `chat_output_budget_context` 用例：先按请求预算检查上下文上限，再应用服务输出 cap），运行[Serving 特性验证](../../validation/serving/README.md)：
   ```bash
   python3 -m validation.serving.run_serving_validation \
     --spec "$TASK_INPUT" \
     --service-root "$TARGET_REPO" \
     --target-descriptor "$EVIDENCE_DIR/target-descriptor.json" \
     --manifest "$EVIDENCE_DIR/serving_manifest.yaml" \
     --behavior-evidence "$EVIDENCE_DIR/serving-behavior.json" \
     --output "$EVIDENCE_DIR/serving-validation.json"
   ```
   确认 `status == "passed"`、`metadata.scope == "runtime"`，且无 `skipped` 或重复探针。
2. 按合同关闭诊断插桩执行 clean A/B 性能对比（`validation/performance/compare_performance.py`）；未达标时进入[Serving 优化工作流](../serving-optimization/workflow.md)。
3. 按合同对同一 `source_revisions` 执行完整 split 精度评测（`validation/accuracy/run_accuracy.py`）。

## 4. 终审门禁

运行统一终审门禁（输出必须位于被测服务目录与所有输入之外）：
```bash
python3 -m validation.release_gate \
  --spec "$TASK_INPUT" \
  --target-descriptor "$EVIDENCE_DIR/target-descriptor.json" \
  --serving "$EVIDENCE_DIR/serving-validation.json" \
  --performance "$EVIDENCE_DIR/performance.json" \
  --accuracy "$EVIDENCE_DIR/accuracy.json" \
  --output "$EVIDENCE_DIR/release-gate.json"
```
如具备隔离重放证据可追加 `--replay`；否则终审报告会在 `unverified_boundaries` 中记录 `isolated_replay_not_provided`。

## 5. 可选：毕业等价对比模式（`graduation_compare`）

专仓孵化模型毕业合入 `pypto-serving` 时，在 `input_spec.yaml` 中将 `target.type` 设为 `graduation_compare` 并填写 `target.model_family` 与 `target.graduation_thresholds`（`max_accuracy_drop_percent` 与 `max_slowdown`，其中 `max_slowdown < 1.0` 表示强制提速）：

1. **冻结双端身份**：
   - **基线（`--package` / `--baseline-package` + `--graduation-baseline`）**：已通过孵化的独立服务制品目录（默认 `flexible`），以及包含基线 `identity` 与按 `spec` 配置提供的 `accuracy` 和/或 `performance` 的基线证据 JSON（`accuracy` / `performance` 仅在 `spec` 配置对应合同时必需）。注意：`graduation-baseline.json` 的顶层 `identity` 以及嵌套的 `accuracy.identity`、`performance.identity` **只能包含** `{spec_sha256, package_sha256[, pypto_revision]}`，**不得包含 `target_type`**（`release_gate.py` 会与不含 `target_type` 的 `identity["baseline"]` 做严格相等校验）。
   - **候选（`--target-descriptor`）**：绑定主仓 `source_revisions` 与 `model_family` 的描述符 JSON，不得覆盖或污染基线身份。
2. **候选服务校验（追加 `--baseline-package`）**：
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
3. **双基线性能与精度对照**：在 `profiling_enabled: false` 与同一负载矩阵下完成候选 clean A/B 性能测量与完整 split 精度评测。`release_gate.py` 会分别执行：`--performance` 对照 `performance.baseline`（按 `performance.max_slowdown` 校验），`--graduation-baseline` 对照孵化独立包基线（确认 `workload_sha256` 一致，按 `target.graduation_thresholds.max_slowdown` 与 `max_accuracy_drop_percent` 校验）。
4. **毕业终审门禁（输出须位于基线包、服务目录与所有输入之外）**：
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
