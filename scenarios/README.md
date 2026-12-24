# 场景

本仓库收敛为 4 个核心 `schema: 2` 场景，每个场景目录包含独立的 `input_spec.yaml`、`goal.md` 和 `workflow.md`：

- [model-incubation](model-incubation/goal.md) — 独立孵化（从零生成或封装已有 PyPTO 模型，`standalone_artifact` / 默认 `flexible`）。
- [model-integration](model-integration/goal.md) — 主仓直通集成（接入 `pypto-serving`，`pypto_serving_integrated`）。
- [graduation](graduation/goal.md) — 毕业等价对比（独立基线包 vs 主仓集成候选，`graduation_compare`）。
- [serving-optimization](serving-optimization/goal.md) — 已有服务性能与资源优化（支持 `standalone_artifact` 或 `pypto_serving_integrated`）。

## 历史入口归口

| 原任务类型 | 现行入口 |
| --- | --- |
| 模型从零生成 / 已有 PyPTO 模型适配 / 后端迁移 | [model-incubation](model-incubation/workflow.md) |
| 已有代码部署验证 / 版本与环境升级 / 最终交付回归 | 对应目标场景（`model-incubation` 或 `model-integration`）+ `python3 -m validation.release_gate` |
| 运行问题诊断 | [diagnostics/](../diagnostics/README.md) 或 [serving-optimization](serving-optimization/workflow.md) |
| 参考实现对比 | [serving-optimization](serving-optimization/workflow.md)（性能/精度对照）或 [graduation](graduation/workflow.md)（基线 vs 集成） |
