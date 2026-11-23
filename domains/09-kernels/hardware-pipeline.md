---
id: "opt-hardware-pipeline"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels", "opt-streaming-state", "opt-cube-tile-budget", "opt-attention-execution", "opt-host-device-overlap"]
sources: ["https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/hardware/chip-architecture.md", "https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/passes/30-skew_cross_core_pipeline.md", "https://github.com/hw-native-sys/pto-isa/blob/f83d4b7e4be0a4ca9805944ae2d9ce8c84e581f7/.claude/skills/pto-isa-flash-atten-a3-pipeline/SKILL.md", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/cube-tile-tuning.md"]
tags: ["kernels", "ascend", "cube", "vector", "mte", "fifo", "pipeline"]
---

# 昇腾 Cube、Vector、MTE 流水与核映射


## 改动对象与诊断入口

改动前，load→Cube→Vector→store顺序执行，或cross-core两边互等；改动后，用互不覆盖的缓冲与正确事件协议，让下一tile的数据搬运/矩阵计算与上一tile的Vector处理重叠。适合QK→softmax→PV、projection+epilogue和分块GEMM；它优化片内/跨核流水，Host/Device异步是另一层。先确认MTE传输、Cube与Vector等待确在关键路径，不能因两种引擎都有busy就宣称已重叠。

## 支持检查与修改步骤

先从目标SoC/安装toolchain确认A2、A3或A5，再记录AIC/Cube、AIV/Vector、Mat/L1、Acc/L0C、Vec/UB和GM传递关系；容量与核数以目标编译report/平台资料为准，不带入别代常数。[Chip Architecture / The three execution tiers、AICore](https://github.com/hw-native-sys/simpler/blob/31f9e72ee6832cd198b77df18c1c305e7fd83676/docs/hardware/chip-architecture.md) 区分Host控制、AICPU调度、AICore计算及架构专有存储/一致性；它不授权删跨架构cache维护。

先把依赖拆成producer/consumer，标记每个slot的EMPTY→READY→读完→可覆盖，再加双/多缓冲与prologue/steady/epilogue。对same-core搬运流水和cross-core FIFO分开审阅：前者可复制buffer推进load/compute，后者必须保持消息序，不可只把第一个push提到前面。softmax rescale等loop-carried状态仍须正确串接；返回完成前必须drain末尾所有tile与slot reader。

[SkewCrossCorePipeline / Behavior、Skew depth、Limitations](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/passes/30-skew_cross_core_pipeline.md) 给出固定版本事实：可静态skew的单round-trip producer前跑，consumer、多round-trip或动态bounds会降为Sequential，FIFO顺序未被一般verifier完整建模。因此改stage不保证更多overlap，必须看生成IR、实际独立buffers和槽位寿命。不要从该pass名字推断dynamic loop已软件流水。

## 有限试验、验证与退出

固定tile与workers，比较顺序、浅流水、一个由资源允许的更深候选，再联合tile；每增加depth都重新预算score/P/PV、exp_max、C2V payload与同时活跃算术。观察MTE2/MTE3、Cube/Vector等待、真实swimlane重叠、资源峰值及完整entry时间；省调度不等于省HBM流量。验证trip少于depth、不整除、tail、两次runtime复用、slot wrap、无有效任务仍参与barrier与每个最终输出；超前覆盖或少drain可表现为偶现错数据/死锁，应退浅流水并保留必需同步。

## 精确来源与架构边界

[A3 Flash Attention pipeline / Scope、Working Rules](https://github.com/hw-native-sys/pto-isa/blob/f83d4b7e4be0a4ca9805944ae2d9ce8c84e581f7/.claude/skills/pto-isa-flash-atten-a3-pipeline/SKILL.md) 只覆盖A3固定shape非causal prefill，要求exp ring与QK preload一致、host验证FIFO范围；它不覆盖causal、GQA/KV decode或A5。[Cube Tile Tuning / practical constraints](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/cube-tile-tuning.md) 支撑物理资源预算。上述是来源机制，本卡不把A3配方移作A2/A5默认，也没有device收益结论。
