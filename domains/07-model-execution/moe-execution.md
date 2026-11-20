---
id: "opt-moe-execution"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-model-execution", "opt-expert-placement", "opt-comm-overlap", "opt-cube-tile-budget"]
sources: ["https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md#define-the-model-contract", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#23-moe-two-independent-problems"]
tags: ["model-execution", "moe", "dispatch", "combine", "grouped-gemm"]
---

# MoE：dispatch、专家计算与 combine 协同


## 具体改动与价值

改动前，router 后逐 token/专家搬运并执行小 GEMM，combine 等全部专家完成；改动后，把同一专家的 token 排成可计算块，带 route/row 映射 dispatch，专家侧按真实占用执行 grouped GEMM，再按原 token、top-k 分支和权重 combine。适合路由稀疏且专家权重/通信是瓶颈的模型；dense 模型没有可直接打开的 MoE 优化。先分 router、计数/路由、payload、专家 GEMM、combine 各阶段，不能把所有等待归为网络。

## 支持检查与改造位置

核对 checkpoint 的专家数量、top-k、共享专家、路由归一化及量化 scales，检查 runner 的 EP rank ownership 与实际 kernel ABI。[Model Integration / Define the Model Contract](https://github.com/hw-native-sys/pypto-serving/blob/61b350e01a57afe9aea4a15af648f3a09f170049/docs/developer-guide/model-integration.md#define-the-model-contract) 要求拓扑先校验；MoE EP 与 attention DP 可能复用物理 ranks，不能按轴相乘猜设备数。先保持 token 与每条 route 的稳定序号，生成专家 counts/offsets 和逆映射；dispatch 只搬计算必需的载荷及正确 scales，专家处理有效行，padding 不参与统计与 combine。随后把同专家的小行合成较大 M，分别调整 Cube tile 和 Vector quant/epilogue tile，不要为放大 M 直接撑爆 UB。

通信协议把 count 与 payload 的完成状态分开，确保消费者在数据发布后再读；在途 receive buffer 不能提前复用。[DeepSeek §2.3 MoE: two independent problems](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#23-moe-two-independent-problems) 记录该实现 INT8 直接 dispatch、通知原语/完成窗口与拆 wait-task 的约束。它是实现专有协议证据，不能给其他 collective 机械替换 AtomicAdd。实际调优一次改 dispatch 或 combine 一个方向，先小规模数值检查，再覆盖目标 world size 的活性，避免只在两 rank 成功。

## 调节与机制特定验收

观察每专家 token 分布、最慢 rank、空专家、通信字节、每专家有效行/物理 tile 比、ready queue 空转和 combine 等待；专家不均衡时增加全局 batch 未必改善。对比 receive tile、量化位置和路由权重与 dequant 合并，保存公共 rounding 边界；改变乘法顺序需数值论证。验证重复 route、零 token 专家、极端热点、跨 rank token、prefill/decode、取消与溢出，不能静默 drop token 来美化吞吐。

## 退出与来源范围

协议超时、映射错或容量不足先回到已有正确 dispatch/GEMM/combine，保留全部 route 与原顺序合同；跨 rank buffer 释放须等完成。上述精确案例支撑专家计算和 collective 是两类独立问题，历史多卡 hang 不能被局部 kernel 校验排除。目标 runner 是否支持具体低位传输/分组算子仍需逐项核实，本卡没有设备性能结论。
