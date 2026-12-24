# Model Incubation 工作流

本流程覆盖从零生成模型服务与封装已有 PyPTO 模型两类独立孵化任务（`target.type: standalone_artifact`、`packaging_profile: flexible`）。Agent 可自主选择实现路径与最省成本的验证顺序，但须满足终审契约与防作弊红线。

## 1. 预检与输入核对

1. 复制 `input_spec.yaml` 到仓库外填写并通过 `TASK_INPUT` 传入；运行无卡预检（不传 `--repo` / `--changed-file` 时仅校验 Spec 基础结构；要启用 `readonly_paths` / `--readonly-pattern` 只读 Diff ACL 检查，必须传入 `--repo "$WORKSPACE" --base-ref "$BASE_REF"` 或 `--changed-file`）：
   ```bash
   python3 -m validation.preflight --spec "$TASK_INPUT" --repo "$WORKSPACE" --base-ref "$BASE_REF"
   ```
2. 核对外部 checkpoint、tokenizer、运行环境脚本、拓扑（`dp`/`tp`/`ep`）、`execution_mode`、`execution_batch_sizes`、`features.required` 与可选 `existing_model` 源版本；如需安装/核验 CANN 或 PyPTO 栈，优先使用已安装的 `hw-native-sys/pypto-skills` 工具插件。

## 2. 实现与快速自检

1. 按模型与部署拓扑自由组织服务代码与 `./run.sh` 启动入口（避免运行期在制品内写入 `__pycache__`/`.pyc`），确保依赖自包含且不含 `vllm`/`vllm-ascend`。
2. 涉及已有 PyPTO 模型适配时，优先复用其已验证算子、权重布局与状态管理，重点补齐调度、KV/prefix cache、采样、HTTP/SSE、`/metrics` 与并发生命周期回收。
3. 迭代期优先运行廉价快检：静态 manifest 检查（`--static-only`）、单卡短生成、受影响组件/状态回归；若涉及数值差异，按[分层精度验证](../../domains/pypto-serving-design/model-validation/layered-precision-verification.md)定位。失败假设可记录到 `python3 -m validation.negative_boundaries record` 避免重复踩坑。

## 3. 服务、性能与精度验证

1. 准备包外 `serving_manifest.yaml` 与定向行为证据（覆盖 `features.required` 中无法仅靠 HTTP 探针证明的特性，包括 `chat-output-budget` 的 `chat_output_budget_context` 用例：先按请求预算检查上下文上限，再应用服务输出 cap），运行[Serving 特性验证](../../validation/serving/README.md)。
   > **关键约束（隔离重放一致性）**：用于 `standalone_artifact` 终审的 runtime 验证必须针对无 `.git` 的**隔离重放副本**执行（`--service-root "$REPLAY_DIR"`），确保报告中的 `serving["metadata"]["service_root"]` 指向隔离重放副本（**不得**等于 `--package` 对应的 `$DELIVERY_DIR`）；否则 `validation.release_gate` 会拒绝通过。
   ```bash
   python3 -m validation.serving.run_serving_validation \
     --spec "$TASK_INPUT" \
     --service-root "$REPLAY_DIR" \
     --manifest "$EVIDENCE_DIR/serving_manifest.yaml" \
     --behavior-evidence "$EVIDENCE_DIR/serving-behavior.json" \
     --output "$EVIDENCE_DIR/serving-validation.json"
   ```
   确认 `status == "passed"`、`metadata.scope == "runtime"`，且无 `skipped` 或重复探针。
2. 如合同包含性能要求：关闭所有诊断插桩，按相同权重、请求矩阵、采样与预热执行 clean A/B，并用 `validation/performance/compare_performance.py` 核对逐点统计量与 SLO；差距较大时转入[Serving 优化工作流](../serving-optimization/workflow.md)。
3. 如合同包含精度要求：对冻结后的同一制品执行完整 split 评测，并用 `validation/accuracy/run_accuracy.py` 核对分母与得分。

## 4. 隔离重放与终审门禁

1. 将最终制品复制到无 `.git` 源码检出目录 `$REPLAY_DIR`（`!= $DELIVERY_DIR`），使用匹配权重、运行环境与设备重放 `./run.sh`，确认普通/流式/并发请求、状态续接、平滑退出与 HBM/槽位释放；确保 `replay.json` 的 `service_root` 与 `serving-validation.json` 的 `metadata.service_root` 完全一致。
2. 将所有包外证据交给统一终审门禁（输出路径必须位于制品、重放目录与所有输入之外）：
   ```bash
   python3 -m validation.release_gate \
     --spec "$TASK_INPUT" \
     --package "$DELIVERY_DIR" \
     --serving "$EVIDENCE_DIR/serving-validation.json" \
     --replay "$EVIDENCE_DIR/replay.json" \
     --performance "$EVIDENCE_DIR/performance.json" \
     --accuracy "$EVIDENCE_DIR/accuracy.json" \
     --output "$EVIDENCE_DIR/release-gate.json"
   ```
   未配置性能或精度合同时可省略对应参数，门禁会在 `unverified_boundaries` 中如实标注。若需兼容 12 文件布局，`schema: 2` 规格须设置 `target.packaging_profile: strict_12_file` 并继续使用 `validation.release_gate`；`validation/delivery/validate_delivery.py` 仅用于旧版 `schema: 1` 规格（默认强制检查单进程 CLI 参数）。
