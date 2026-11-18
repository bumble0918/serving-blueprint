---
id: "opt-tool-wait-retention"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-tiered-state", "opt-prefix-state-budget", "opt-cost-admission", "opt-job-critical-path"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/tool-calling.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/memory/kv_cache.py"]
tags: ["agent-sessions", "tool-wait", "retention", "resume"]
---

# 工具等待期间的状态保留、卸载与恢复


## 具体改动与何时尝试

将“工具调用后始终占用完整设备状态”改为基于等待长度与恢复成本的保留/释放/卸载策略，恢复时按已提交会话前沿续算。
适用于 Agent 多轮工具等待造成 HBM 被空闲会话占满、恢复突发又伤害活跃 decode 的服务。短等待时卸载成本可能超过节省。
先检查当前框架是否已把可复用 prefix 转为可淘汰 cache；不能把可淘汰缓存字节都称为不可回收的活跃占用。

## 实际支持检查

Tool call 是 API/解析事件，不自动建立可恢复模型 checkpoint。列出文本/token history、KV、递推/卷积状态、parser、RNG 与 adapter 身份。
无 snapshot/restore 时可选择保存历史并重算；禁止只保存 KV 却丢失混合模型其他状态。
先复用[分层状态机制](../06-state/tiered-state.md)和[prefix 管理](../06-state/prefix-state-budget.md)，本卡只增加等待与恢复策略。

## 使能与调节步骤

1. 在完整提交的工具调用边界冻结会话前沿；将等工具的 job 从活跃 decode 队列移除，保留有界会话记录。
2. 初版比较两种明确策略：保留可淘汰 prefix；释放设备状态并在结果返回后重算。量出等待分布、重算时间和内存时间积，再引入 offload。
3. 若可卸载，完成快照并排空在途读者后才能释放设备页；恢复时校验模型、prefix、adapter 和 frontier，先预留空间再恢复，未完成不得入 runnable 队列。
4. 按恢复 deadline、等待历史或内存压力决定保留期限；工具“可能快返回”只可用作预测，不能提前发布模型状态。
5. 恢复突发受 session/job 配额和 token 准入限制，不能绕过活跃请求队列；取消工具及其子任务时同时释放待恢复引用。

## 验证与退出

覆盖工具立即返回、长等待、永不返回、超时取消、多工具乱序返回、模型升级和 prefix 被淘汰。
比较恢复后输出/状态/工具解析一致性，不能把重复执行工具或重复输出当模型重算的一部分。
测设备驻留字节×时间、卸载/恢复流量、恢复 TTFT、活跃 decode ITL、job 成功率和成本；只降低 HBM 不能证明体验改善。
无可靠恢复协议时选重算或原保留路径；策略切换需保持旧 checkpoint 可用到新状态确认。

## 精确来源与边界

- [Serving tool calling](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/tool-calling.md)：工具调用/工具结果的 API 回合语义；不等于已实现工具等待状态卸载。
- [Serving KV/prefix 管理实现](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/pypto_serving/serving/memory/kv_cache.py)：请求引用与缓存状态的入口，具体混合模型 checkpoint 仍由 adapter 核查。
本卡的等待预测和 offload 策略为设计假设；未声称当前 Serving 已有会话状态管理器或自动预取开关。
