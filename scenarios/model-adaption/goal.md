# Model Adaption 任务目标

根据 `TASK_INPUT`（由本目录 [input_spec.yaml](input_spec.yaml) 复制并填写的包外输入），准备目标 CANN 与 PyPTO 软件栈，直接复用 `existing_model` 中已有的优化 PyPTO 模型实现，构建一份独立的端到端 PyPTO 推理服务交付包，完成服务合同与真机生成正确性验证并输出离线中文 HTML 报告。

开始前先读取仓库根目录的 `AGENTS.md` 与 `scenarios/README.md`，以及本场景的 `input_spec.yaml`、`goal.md` 和 [workflow.md](workflow.md)，再按当前阶段读取所需的 skills、domains、diagnostics 和 validation 资料。

## 核心约束

1. **外部资产与只读边界**：模型权重、tokenizer、CANN 安装前缀、Python 激活脚本、PyPTO/PTO-ISA 源码、设备分配与交付目录均由 `TASK_INPUT` 指定。`existing_model.source_root` 基线源码、模型权重、Blueprint 与 `TASK_INPUT` 保持只读，不把权重、编译缓存、wheel、测试、日志、manifest 或报告写入交付包。
2. **直接复用已有 PyPTO 模型**：以 `existing_model.source_root` 中的 PyPTO 模型实现作为权威模型主体直接复用和整合，不重写已经验证的 PyPTO 算子或数值路径；仅在阶段 3 发现明确 ABI 缺口或真机正确性缺陷时做最小范围修正并记录原因。
3. **严格 12 文件交付白名单**：最终交付目录 `delivery.output_dir` 必须命名为 `pypto-serving-{deployment.served_model_name}`，仅包含 `README.md`、`pypto.pin`、`requirements.txt`、`run.sh` 以及 `serving/{api,distributed,engine,kv_cache,model,runtime,schedule,weight}.py`，禁止包含 `__pycache__/`、`.pyc` 或其他任意文件（`run.sh` 应使用 `PYTHONDONTWRITEBYTECODE=1` 或 `python -B` 避免运行期写入字节码）。生产服务不得依赖 Blueprint、vLLM、`pypto-serving`、`pypto-lib` 源码或 Torch fallback，执行路径使用 PyPTO JIT 分层与 L3 `DistributedWorker`。
4. **执行形态与特性口径**：`model.execution_mode` 为 `separate` 时分别接入 `prefill_fwd` 与 `decode_fwd`；为 `unified` 时接入支持 pure prefill、pure decode 与 mixed batch 的 `model_fwd`。按 `model.execution_batch_sizes` 验收每个 DP 副本的真实请求 batch `B`，按 `features.required` 实现连续批处理、动态预算 chunked prefill、分页 KV/状态管理、采样、HTTP/SSE、Prometheus `/metrics` 与指定并行拓扑（TP/DP/EP）。
5. **同一制品身份绑定**：所有外部验证证据与最终摘要必须绑定相同的 `{spec_sha256, package_sha256, pypto_revision}`。任一验证项未通过时如实保留失败状态、证据与恢复动作，不伪造或跳过检查。

## 里程碑

```text
1. 检查/安装 CANN 与 PyPTO 软件栈（pypto / simpler / ptoas）
→ 2. 审计已有 PyPTO 模型并按严格 12 文件交付白名单实现服务层
→ 3. 验证服务合同（run_serving_validation）与真机生成正确性
→ 4. 输出外部验收摘要与中文离线 HTML 报告
```
