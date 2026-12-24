# Model Integration 工作流

适用于关键模型直接接入 `pypto-serving` 的主仓直通场景（`target.type: pypto_serving_integrated`）。具体内部实现遵循目标仓 `AGENTS.md`，本流程仅约定跨仓验收与证据口径。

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

1. 准备包外 `serving_manifest.yaml` 与定向行为证据，运行[Serving 特性验证](../../validation/serving/README.md)：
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
