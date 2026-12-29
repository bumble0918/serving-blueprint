# Serving 优化工作流

## 入口

已有 PyPTO Serving 需要改善 TTFT、TPOT、ITL、吞吐、goodput、容量、稳定性或资源成本时进入本流程。

## 阶段

1. 读取 `TASK_INPUT`、源码、权重、runtime、拓扑、请求和验收合同。
2. `task.mode: optimize` 时按 `existing_service` 的源码、版本和 argv 复现已有服务。从模型生成场景进入时，使用该场景已通过功能准入的定制服务。核对普通和流式 API、状态、batch、缓存、停止和资源回收，将通过正确性检查的版本作为只读 baseline。
3. 使用 vLLM-Ascend 或任务指定实现建立匹配对照。生成场景已有同一制品、同一环境和请求合同的基线证据时，核验后复用。
4. 运行 validation/serving/ 的静态和运行时检查，确认候选服务仍支持输入要求的 API、CLI、metrics、生命周期和 serving 特性；对 `chat-output-budget` 提交 `chat_output_budget_context` 行为证据，确认先做 context 检查再应用输出 cap。
5. 读取 Serving Profile 设计、diagnostics/pypto-serving-profiling.md、diagnostics/e2e-trace.md 和当前症状对应的诊断。
6. 按固定 warmup 启动 bounded profile window，生成 serving trace 和每个实际 rank 的 Simpler Host STRACE。
7. 检查 trace 完整性，关联请求、batch、invocation、rank、device 和 task，形成一个可证伪的瓶颈假设。
8. 从通用 serving 设计或 PyPTO kernel 优化技能中选择一个与瓶颈匹配的机制，记录预期收益和代价。
9. 在隔离编辑面实施候选。每轮只改变一个机制，冻结输入、reference、容差、指标定义和验收门槛。
10. 运行受影响的组件或整网精度、correctness、state、capacity、failure regression 和 validation/serving/ 特性回归。涉及 PyPTO 模型、权重、量化、状态或 kernel 时，按[分层精度验证](../../domains/pypto-serving-design/model-validation/layered-precision-verification.md)判断 L1、L2 和 L3 的影响范围。
11. 关闭诊断插桩，使用相同请求、状态、设备和统计口径做 clean A/B。
12. 接受、拒绝、回滚或记录未决状态。达到任务目标后，将最终候选及其包外证据交给交付回归。由模型生成进入本场景时，将候选返回生成工作流完成准确率和独立部署。[交付回归](../delivery-regression/workflow.md)

## Serving 与 Kernel 交接

Serving trace 和设备证据都指向算子时，进入 [PyPTO Kernel 优化技能](../../skills/opt-pypto-kernel/SKILL.md)。局部 kernel 收益必须回到完整 serving 请求合同测量。

## 性能测评

需要正式 serving benchmark 时，依次完成合同和 P/D 预检、固定长度开发验证、AgentX 或任务指定轨迹、结果分析、候选优化、轨迹复测和端到端验收。正式 benchmark 关闭诊断插桩。

## 证据

每次尝试记录 Blueprint commit、Task input hash、源码和 runtime 身份、假设、profile 窗口、代码修改、正确性、性能、资源和决定。证据不足时使用 `inconclusive` 或 `unfinished`。
