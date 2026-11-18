---
id: "opt-pd-balance"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-prefill-budget", "opt-transfer-overlap", "opt-state-affinity", "opt-fault-recovery"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/pd-disaggregation.md"]
tags: ["distributed", "pd", "prefill", "decode", "handoff"]
---

# 引入 Prefill/Decode 分离并调节资源池


## 具体改动与何时值得引入

从一个 worker 同时承担 prefill/decode，改为独立 P/D 资源池，通过显式 handoff 把已确认的 KV 和其他必需状态传给 D。
适用于 prefill 干扰 decode、两阶段资源需求不同，且预期收益能覆盖传输、双池排队和额外资源的场景。短 prompt 或链路慢时，同池 chunk prefill 可能更合适。

## 支持检查：分离之前必须存在的路径

P/D 双端需相同模型身份、可转换或兼容的 KV layout、token frontier、采样/parser 配置以及请求状态恢复能力。
递推模型、MTP 或混合 attention 不能只搬 KV：最后状态、bootstrap hidden 等必须由模型 adapter 列明。
检查实际 runtime 分配 owner 的 retain/release 和 transfer completion；“同地址可达”不证明 lifetime 正确。
没有实现时先保留同池服务，隔离开发单请求 handoff adapter；不得因为有通用 router 就宣称任意新模型支持 PD。

## 已有 adapter 的具体入口

审阅快照的现成 PD adapter 限定 DeepSeek V4 Flash DSpark K7、greedy、匹配权重与缓存格式。已有匹配路径时使用模型文档中的 `--pd-role prefill|decode` 与 `--pd-config` 接线，并让外部 Router 采用同一协议配置；不复制固定设备数、上下文或内存参数到新模型。
还需核对文档要求的 PyPTO `chip_service_factories`、`retain_service_tensor`、`release_service_tensor`、Simpler owner-local allocation retain，以及 RunConfig 的 `backend_type`/`execution_mode`。其中部分 hooks 尚非上游公共 API；若实际安装缺失，不以旧 runtime fallback 冒充支持。
不满足这组 adapter 前提时，下面是接入新模型/格式的实施职责，不能只添加上述两个 CLI 参数。

## 使能与改造步骤

1. 为每个 handoff 固定 request/plan、源/目的 boot identity、状态格式、有效区间和目标 rank 映射；不把本地地址当跨节点身份。
2. P 保留源页，D 预留目的页及可写 suffix；传输成功并验证范围/版本后才原子提交给 D，未完成页不可被 prefix 命中或 decode 读取。
3. 对协议允许流式发布的 cache 组，把确认过的 chunk 逐段传输可与下一段 prefill 重叠，前提是源页不被覆盖且传输路径真正独立。固定 adapter 的 full-history compressed KV/index 按 chunk，rolling target KV 只在 final handoff；最终 state/bootstrap hidden 始终需要，不因 prefix 命中而省略。
4. D 进入普通 decode 后与 P 源清理分开计时和所有权；断连、timeout 或 HTTP 200 都不等于原生传输已停止。
5. 先同拓扑、单 P/D、无 prefix 验证，再逐个增加 prefix、异构 TP 或多节点池，不能一次组合全部变化。

## 池比例与调节

测 P/D 到达工作量、处理率、排队与传输 bytes/time，再调两池规模、batch/token 上限与配对路由。
固定总设备和网络预算比较，不用增加一倍设备后的总吞吐证明架构胜出；统计空闲碎片和启动成本。
不同拓扑有时只允许整份 replicated-page 映射，并不支持通用 sharded-layout 转换。外部并发上限也不是模型 batch/HBM 容量保证。

## 验证与退出

覆盖 chunk 边界、prefix 双端不同命中、长短请求、取消、传输失败、重复 plan、节点重启、目的容量不足和旧身份。
核对 D 恢复后的 token/位置/状态、没有重复输出，以及失败页未回池；测端到端 TTFT/ITL/goodput 和独立 P/transfer/D 阶段。
若 transfer/双池队列抵消收益，保持同池 reference；失败转重算只在协议明确允许且未重复发布输出时进行。

## 精确来源与约束

- [Serving PD 文档](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/pd-disaggregation.md)：“Requirements”“Configure and start”“Execution, extension and shutdown”给模型/采样/owner-local hooks、protocol 和安全退役约束。
- 同文的 prefix 与 asymmetric topology 条件仅指该 adapter；部分 hooks 文档明确尚非上游公共 API。不能拿多仓 HEAD 当可部署兼容组合。
本卡是覆盖主机制与资源池调节的设计指导；未在本轮安装 Mooncake、启服务或复验文档中的结果。
