# Serving Optimization 任务目标

根据包外 `TASK_INPUT`（由 [input_spec.yaml](input_spec.yaml) 复制填写），以 `existing_service` 为只读基线，通过有界 profiling 定位瓶颈并做隔离候选优化，在满足功能、稳定性与精度合同的前提下改善 TTFT、TPOT、ITL、吞吐或资源成本。

开始前先读取根目录 [AGENTS.md](../../AGENTS.md)、本场景 [input_spec.yaml](input_spec.yaml) 和 [workflow.md](workflow.md)；本场景同时适用于独立服务制品（默认 `target.type: standalone_artifact`、`packaging_profile: flexible`）和主仓集成服务（可按模板注释切换为 `target.type: pypto_serving_integrated` + `model_family`）。

## 核心约束

1. **公平对照与反作弊**：baseline 与 candidate 必须使用相同的模型权重、负载矩阵、采样、预热、设备与统计口径。正式性能比较必须关闭诊断插桩执行 clean A/B，逐点满足 `performance.max_slowdown` 与已填 SLO，不能用吞吐掩盖延迟退化。
2. **只读边界与单机制隔离**：不修改 `TASK_INPUT`、基线源码/参考实现、数据集、`contracts/`、`scripts/` 或 `validation/`；每轮候选尽量只验证一个机制，保留失败证据与回退理由。
3. **精度与服务不退化**：涉及数值、状态、权重或 kernel 改动后，必须补跑受影响的精度/状态与服务特性回归；最终候选必须通过完整数据集 split 评测并达到 `accuracy.score_threshold_percent`。
4. **诚实终审与失败边界**：所有最终证据绑定同一候选身份并交由 `python3 -m validation.release_gate` 判定。被证伪或触发约束冲突的假设写入 `negative_boundaries.jsonl`，避免重复尝试。

## 预期产物

- 经 clean A/B 与完整精度验证的候选服务（独立制品或目标仓集成提交）。
- 包外性能对照、精度评测、Serving 验证及终审门禁报告（独立制品须含隔离重放证据）。
- 候选尝试记录（假设、前后指标、取舍理由及负边界账本条目）。
