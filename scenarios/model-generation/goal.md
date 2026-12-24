# Model Generation 任务目标

根据 `TASK_INPUT`（由本目录 [input_spec.yaml](input_spec.yaml) 复制并填写的包外输入），从模型规格与外部 checkpoint 生成 PyPTO 整网与独立推理服务交付包，完成输入指定的功能、性能、完整数据集准确率与隔离部署验收。

开始前读取仓库根目录的 `AGENTS.md` 与 `scenarios/README.md`，以及本场景的 `input_spec.yaml`、`goal.md` 和 [workflow.md](workflow.md)，再按当前阶段读取所需的 domains、diagnostics、implementations、skills 和 validation 资料。

真实模型权重、tokenizer、PyPTO 运行环境、Simpler、PTOAS、pto-isa、vLLM-Ascend、设备分配和交付目录都从 `TASK_INPUT` 读取。核对实际加载路径和版本，不把实体资源复制进仓库或交付包。输入、参考源码、比较器、Blueprint 和只读参考不属于候选编辑面。

`model.execution_mode` 为 `unified` 时，模型入口必须在同一次设备模型调用中支持 pure prefill、pure decode 和输入要求的 mixed batch。为 `separate` 时分别实现 prefill 和 decode 入口。逐项验收 `execution_batch_sizes` 中每个 DP replica 的真实请求 B，不用 HTTP 并发、小 batch 轮转或逐请求网络循环替代。

服务必须按输入实现真实权重分片、状态所有权、连续批处理、KV/prefix cache、sampling、HTTP/SSE、增量输出、取消、EOS、错误回收和启用的 speculative decoding。使用 PyPTO JIT 分层和实际 L3 `DistributedWorker`。最终服务包严格遵循 12 文件交付白名单，不得依赖 Blueprint、vLLM、`pypto-serving`、`pypto-lib` 源码或 Torch fallback。

## 里程碑

```text
输入与运行栈核验
→ PyPTO 整网实现与真机准入
→ 定制推理服务生成与特性验证
→ vLLM-Ascend 同负载对照与性能达标（按需 profiling 与优化）
→ 完整数据集准确率评测
→ 独立部署重放
→ 交付检查（evidence/final/summary.json）与中文离线 HTML 报告
```

性能合同、采样、prefix cache、预热、请求数、重复次数、TTFT/TPOT 统计量和阈值全部读取 `TASK_INPUT`。逐点 TTFT/TPOT 必须满足输入的 `performance.max_slowdown`，不能用吞吐覆盖失败指标。准确率读取 `accuracy.score_threshold_percent`，不能修改 reference、阈值或输入来获得通过。

性能不足时先使用真实请求到设备的 profiling 归因，区分 Host、runtime、通信、device、pure P、pure D、mixed、draft、verify 和 restore，再选择对应 serving 或 PyPTO kernel 机制。最终证据必须绑定同一最终制品，写入 `evidence/final/summary.json`，并满足本场景和交付工作流定义的验收条件。
