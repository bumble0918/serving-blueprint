# 验证

本目录提供 serving spec、推理服务特性、正确性、性能、profiling 和交付检查。真实模型、权重、runtime 和设备通过 `TASK_INPUT` 或命令行参数传入。

## 验证顺序

以下顺序为端到端完整交付的推荐推进路径；局部开发与单点优化可按需独立调用对应校验器，但最终准入须补齐任务合同要求的全部检查。

```text
spec 和外部资源预检
→ smoke correctness
→ 状态和请求生命周期
→ serving 特性验证
→ baseline/对照
→ profiling 结构检查
→ clean performance
→ accuracy
→ 独立部署
```

模型精度验收还需要按 PyPTO 模型分层精度方法完成组件数值、整网执行和完整数据集三层检查。分层方法位于 [PyPTO 模型精度验证](../domains/pypto-serving-design/model-validation/README.md)，结果执行入口位于 `accuracy/`。

诊断插桩不能用于正式性能成绩。所有正式结论绑定同一最终制品和输入合同。

## 目录

- `preflight.py` 无卡预检（Spec 基础检查与显式只读 Git Diff ACL，防重命名/未跟踪/路径穿越绕过）。
- `targets.py` 无状态目标适配（`standalone_artifact`、`pypto_serving_integrated`、`graduation_compare`）与毕业性能矩阵比对。
- `release_gate.py` 统一终审门禁（防重复/skipped/非 passed 探针、隔离重放校验、输出防覆盖）。
- `negative_boundaries.py` 极简 `negative_boundaries.jsonl` 读写与上下文过滤工具。
- `serving/` 验证服务的 manifest、可选单进程启动参数、服务生命周期、HTTP/SSE、`/metrics` 和 serving 行为。命令入口、参数映射和报告用法见 [Serving 特性验证](serving/README.md)。
- `accuracy/` 检查完整 split 的评分结果与门槛。
- `performance/` 保存 benchmark 合同、负载回放说明和性能结果比较入口。[性能验证](performance/README.md)
- `profiling/` 保存 trace 结构检查入口。
- `delivery/` 复用 `release_gate.py` 核心原语兼容旧版 12 文件独立部署包验收。[交付验证](delivery/README.md)
- 根目录 `scripts/` 保存全仓库共享的证据校验与 trace 处理工具。
- Blueprint 自身的合同和结构自测从仓库根目录运行 `python -m unittest discover -s tests -v`。
