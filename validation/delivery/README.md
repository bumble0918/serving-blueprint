# 独立交付验证

从不含源码 checkout 的目录启动最终包的隔离副本，用真实权重和目标环境运行 Serving 验证，记录请求、并发、状态续接与资源回收。使用该次 Serving 验证的报告作为 `--serving`。性能和完整数据集的结果可以来自生产文件摘要相同的制品，保留原始测量和评测记录。

候选证据的 `identity` 包含 `spec_sha256`、`package_sha256` 和 `pypto_revision`。前两项可在 Blueprint 根目录生成，第三项记录目标环境实际加载的完整 PyPTO commit。

~~~bash
sha256sum "$TASK_INPUT"
python -c 'import sys; from pathlib import Path; from scripts.evidence import package_digest; print(package_digest(Path(sys.argv[1])))' "$DELIVERY_DIR"
~~~

隔离重放的 JSON 包含 `identity`、`service_root`（隔离副本绝对路径）、`checks`（`generated_requests`、`concurrent_requests`、`state_continuation`、`resources_released` 均记录实际判定）和 `artifacts`（至少一个含 `path`、`sha256` 的原始证据条目，路径相对于该 JSON）。保留隔离副本直至校验完成。

~~~bash
python -m validation.delivery.validate_delivery \
  --spec "$TASK_INPUT" --package "$DELIVERY_DIR" \
  --serving "$EVIDENCE_DIR/replay-serving.json" \
  --performance "$EVIDENCE_DIR/performance.json" \
  --accuracy "$EVIDENCE_DIR/accuracy.json" \
  --replay "$EVIDENCE_DIR/replay.json" \
  --output "$EVIDENCE_DIR/final/summary.json"
~~~

该命令核对交付目录与八个生产模块、可执行的 `run.sh`、依赖清单、`pypto.pin` 和最终制品身份，重新计算性能及完整准确率判定。设备上的能力、实际加载的版本和资源回收由外部运行记录提供。成功后用汇总与包外证据生成中文离线报告。[Serving 验证](../serving/README.md) · [性能结果格式](../performance/README.md) · [准确率结果格式](../accuracy/README.md)
