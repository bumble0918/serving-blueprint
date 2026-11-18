---
id: "opt-parallel-topology"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["opt-layer-batching", "opt-moe-execution", "opt-comm-overlap", "opt-state-affinity"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/parallel.md", "https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/user/distributed/03-execution.md", "https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/weight-staging.md"]
tags: ["parallel-comm", "tp", "dp", "ep", "pp", "topology"]
---

# 引入并行执行并选择 TP、DP、EP、PP 拓扑


## 具体改动与适用

把单设备模型执行改为经明确切分的 rank group，或在已有 group 外部署独立副本；再按容量、每请求延迟与总成本选择组合。
适用于权重/状态无法单设备容纳，或单副本容量达不到目标。若单卡已满足 SLO，增加 TP 的通信不一定优于增加 DP 副本。
TP、DP、EP、PP 分别改变算子切分、请求分流、专家放置和层间流水，不是可以互换的四个倍率。

## 当前支持从哪里进入

- 无并行模型：先确认目标 kernel/Runner 是否有分片权重、局部形状与通信实现。只有 CLI 的 `tp` 参数不等于新模型已支持 TP。
- 已有分片未启用：按模型支持矩阵构造设备组，使用匹配的分片 checkpoint/加载规则，确认每 rank 日志和实际执行分工。
- 已启用：用真实到达流比较 TP×DP 候选；固定总设备预算，不能只比较单副本 tokens/s。

## 使能与改造步骤

1. 列出 embedding、attention 头、投影、norm、LM head、MoE 和请求状态的切分轴；对不能整除的轴规定 padding/复制，不得默认所有层同一 TP。
2. TP 对列/行投影规定输入分片、局部结果和 collective 的位置；DP 每副本持有独立可变缓存；EP 需完整 dispatch/combine；PP 需层边界 activation、microbatch 和前沿状态协议。
3. 在模型加载端按 global rank→group rank 映射切权重、scale 和布局；在 Runner 注册通信组和相同形状程序，校验成员、顺序和 epoch。
4. 先对一段模型核对局部与聚合输出，再扩大到全网；若某种切分没有实现，保留支持的拓扑，而非关闭校验强行启动。

## 调节与代价

扫描少量有依据的组规模和副本数量，记录每 rank HBM、实际有效 batch、通信字节/次数和最慢 rank。
小 decode TP 可能被每层通信启动主导；大 prefill 可受益于更多计算资源。PP 需把 bubble、请求排队和跨节点传输算入 TTFT/ITL。
模型若把多个并行轴复用在相同物理 rank，资源数量不能机械相乘；EP 固定宽度也不能按空余设备随意修改。

## 验证与退出

对相同请求验证分片/聚合、不同位置长度、非整除词表/头、重复执行、rank 错误和关服排空；采样/RNG 与缓存身份绑定拓扑。
比较同设备预算下 SLO goodput、尾延迟、每成功请求成本和峰值资源，性能以最慢必要 rank 的请求边界为准。
若通信或副本碎片抵消收益，回到较小 group/更多副本；回退先排空旧拓扑，不能让旧 cache 在新切分下复用。

## 精确来源与边界

- [Serving parallel 文档](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/user-guide/parallel.md)：支持 replica/overlapped placement，拓扑由模型 executor 校验；不是任意模型的 PP 实现。
- [PyPTO 分布式执行](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/user/distributed/03-execution.md)：rank 执行入口；接入目标模型仍需检查 actual Runner。
- [权重 staging 合同](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/weight-staging.md)：LayerContext、rank placement 与 ExpertWeightRule；用于分片加载义务。
本卡是拓扑接入和选择指导，未证明任一新组合可在本轮审阅版本运行，未测服务收益。
