# 优化尝试记录模板

## 基本信息

- `attempt_id`：
- `date`：
- `scenario`：
- `diagnostic`：
- `domain card`：
- `implementation`：
- `workflow`：
- `validation`：
- `operator`：
- `status`：
- `benchmark_stage`：`1-contract` / `2-fixed` / `3-trace` / `4-analysis` / `5-accept`（如适用）

## 目标与合同

- 服务目标：
- 质量要求：
- 负载：
- 资源和拓扑：
- P/D 部署模式：`pd-hybrid` / `pd-disaggregated`，确认依据：
- benchmark 工具、数据集、seed 和 artifact：
- 输入/输出/batch 测试矩阵：
- 性能目标来源：用户目标 / vLLM-Ascend reference / exploratory：
- 目标指标、目标值、允许差异和晋级条件：
- 明确约束：

## 身份

- 模型和权重：
- 服务源码：
- PyPTO/runtime/CANN/Torch：
- Blueprint revision：
- 参考实现：

## 观察与假设

- 观察到的症状：
- 必要测量：
- 当前假设：
- 反例或排除项：

## 动作

- 关联诊断：
- 关联优化卡或 `novel_method`：
- 关联实现指导：
- 父候选或基线：
- 实际修改：

## 结果

- 正确性：
- 性能：
- 性能有效性：`submission_valid`、成功/错误/拒绝/取消/未完成：
- 实际输入/输出 token、TTFT、TTST、ITL、P50/P90/P99、吞吐和 goodput：
- 目标执行 batch、客户端 concurrency、observed effective batch、有效行和 padding：
- 缓存冷热、理论/实际命中、P/D 事件和资源分母：
- 资源：
- profiling 变化：
- 统计和测量边界：

## 决定与限制

- 观察结论：
- 归因结论：
- 采用决定：
- 回滚或保留原因：
- 未验证范围：
- 下一步：
