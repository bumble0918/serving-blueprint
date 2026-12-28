# Serving Optimization 工作流

适用于已有 PyPTO 服务（独立制品或主仓集成目标）的高频性能与资源优化迭代。Agent 可自主决定排查与实验顺序，但正式验收必须满足 clean A/B、精度与终审红线。

## 1. 预检与基线冻结

1. 复制 `input_spec.yaml` 到仓库外填写（主仓集成目标按注释切换 `target.type: pypto_serving_integrated` 与 `model_family`），通过 `TASK_INPUT` 传入并运行预检：
   ```bash
   python3 -m validation.preflight --spec "$TASK_INPUT"
   ```
2. 按 `existing_service` 源码与启动命令复现基线，确认基础 HTTP/SSE、状态续接、并发隔离与资源回收正常，冻结可复现的自基线指标（默认 `performance.baseline: pypto-serving`；若需对照外部参考引擎如 `vllm-ascend`，须同步修改 `performance.baseline` 及可选 `baseline_version`）。

## 2. 有界 Profiling 与假设驱动迭代

1. 读取相关诊断入口（[Profiling 与 Trace 指南](../../methodology/diagnostics/profiling-and-trace-guide.md)、[症状路由树](../../methodology/diagnostics/symptom-routing-tree.md)），优先使用已安装的 `hw-native-sys/pypto-skills` 采集/评测工具，在固定 warmup 后采集有界窗口 trace，将延迟拆解到请求、调度、Host、通信、device 与算子层。
2. 结合瓶颈按需查阅对应参考（Host/Serving 侧参考[服务侧模式与反例](../../methodology/serving-patterns/pypto-serving-patterns.md)，算子热点转入[Kernel 瓶颈与测量](../../methodology/kernel-playbook/01-bottleneck-and-measurement.md)），在隔离工作区做单机制改动；局部 kernel 收益必须回到完整 serving 合同复测。
3. 每次改动后运行受影响的功能、状态与精度回归（涉及模型/权重/算子时参考[分层精度验证](../../validation/accuracy/layered-precision-verification.md)）。
4. 对失败、回退或触发限制的假设，记录至失败边界账本（`entry.json` 需含 `context`、`hypothesis`、`failure_class`、`root_cause_signature`、`reversible_condition` 字段）：
   ```bash
   python3 -m validation.negative_boundaries record \
     --input "$EVIDENCE_DIR/boundary-entry.json" \
     --ledger "$EVIDENCE_DIR/negative_boundaries.jsonl"
   ```

## 3. Clean A/B、精度与终审

1. **关闭所有诊断插桩**，按冻结的 `workload` 矩阵与预热条件执行 clean A/B，通过 `validation/performance/compare_performance.py` 核对逐点 TTFT/TPOT 统计量与 SLO。
2. 性能达标后，对同一候选身份运行完整数据集 split 精度评测（`validation/accuracy/run_accuracy.py`）和 [Serving 特性验证](../../validation/serving/README.md)（含 `chat-output-budget` 的 `chat_output_budget_context` 行为证据：先按请求预算检查上下文上限，再应用服务输出 cap）。
3. 运行统一终审门禁：
   - 独立制品（`standalone_artifact`）：传入 `--package`、`--replay`、`--serving`、`--performance`、`--accuracy`、`--output`；
   - 主仓集成（`pypto_serving_integrated`）：传入 `--target-descriptor`、`--serving`、`--performance`、`--accuracy`、`--output`。
   将结果与尝试记录保存到包外证据目录；若由孵化或毕业流程进入本场景，将达标候选交回原流程完成收口。
