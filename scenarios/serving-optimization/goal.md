# Serving Optimization 任务目标

根据 `TASK_INPUT`（由本目录 [input_spec.yaml](input_spec.yaml) 复制并填写的包外输入），以 `existing_service` 指定的已有 PyPTO 服务为只读基线，通过端到端 profiling 与隔离候选优化改善 TTFT、TPOT、ITL、吞吐、goodput、容量、稳定性或资源成本，完成功能回归、性能达标、完整数据集准确率与独立交付验收。

开始前读取仓库根目录的 `AGENTS.md` 与 `scenarios/README.md`，以及本场景的 `input_spec.yaml`、`goal.md` 和 [workflow.md](workflow.md)，再按症状和当前阶段读取所需的 diagnostics、domains、implementations、skills 和 validation 资料。

先复现并审计 `existing_service` 源码、版本和启动 argv，冻结通过正确性检查的服务 baseline。输入、参考源码、比较器、Blueprint 和只读参考不属于候选编辑面；不把权重、编译缓存、日志或报告写入交付包。

## 里程碑

```text
复现已有服务 baseline 与正确性确认
→ 建立 vLLM-Ascend 或任务指定对照
→ Serving 特性回归
→ 有界 profiling 与瓶颈假设
→ Serving/Host 候选与模型/Kernel 候选（每轮单机制隔离验证）
→ 关闭插桩 clean A/B 性能达标
→ 完整数据集精度
→ 独立部署重放与交付检查（evidence/final/summary.json + 中文离线 HTML 报告）
```

性能合同、采样、prefix cache、预热、请求数、重复次数、TTFT/TPOT 统计量和阈值全部读取 `TASK_INPUT`。逐点 TTFT/TPOT 必须满足输入的 `performance.max_slowdown`，不能用吞吐覆盖失败指标。每个候选记录假设、编辑面、源码/runtime 身份、原始 profile/benchmark、正确性、资源、前后指标和采用或回退理由。

最终证据必须绑定同一最终制品，写入 `evidence/final/summary.json`，并满足本场景和交付工作流定义的验收条件。
