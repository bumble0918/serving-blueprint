---
id: "opt-region-boundary"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-compilation", "opt-selective-fusion", "opt-model-compilation", "opt-dependency-scope"]
sources: ["https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/user/execution/00-compile.md", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/performance-tuning.md", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#43-collapse-l2-submissions"]
tags: ["compilation", "region", "fusion", "critical-path", "predecessors"]
---

# 按服务关键路径选择编译 Region


## 具体改动与诊断

改动前，norm、projection、cast、RoPE 分成多次 Host 调用/小 region，物化 GM 中间值并重复调度；改动后，把可证明共享输入与顺序的连续部分放进同一编译 callable 或 mixed region。也可反向拆开资源过大的 region，让 Cube 与 Vector 各选合适 tile。模型编译边界决定 Host/设备与图级可见范围，kernel 融合决定片内/跨核执行；不能把整个模型包进一个 Python 函数就当作已融合。

## 支持检查与改造步骤

先画公共输入输出、状态副作用和真实 predecessors，标出每个中间值的 dtype、layout、rounding 与最后读者。沿 [Compiling / Concept、Mechanics、Edge Cases](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/user/execution/00-compile.md) 看 pass dump 的 InCore/orchestration 分割，再核对 runner 实际绑定的 callable。先选一个高频、数据流清晰的边界：保留独立 reference，移入 producer/consumer，删除被替代的 GM tensor 与下发，但保留必要的 cast/同步和对外输出。若 fused consumer 还有晚到输入，融合会把本来可早跑的 producer 拖到更晚；把 union of predecessors 与原关键路径对照，不能只数少了几次 launch。

对过大 region，按独立输出轴或阶段拆出可并行块，使用显式正确的读写方向/依赖；换来的 GM handoff 必须计入完整算子，不能只量拆后最短一段。Qwen 的奇数有效 Q-head 行和 row-split 限制说明形状可直接决定融合可行性，不能修改模型头数来迁就编译器。每次检查 Mat/Acc/Vec 的同时活跃值、code size、编译时间与动态形状覆盖，避免融合导致低 occupancy 或为少数 shape 反复编译。

## 验证、成本与退出

用原边界逐阶段对照数值和 mutable state，验证 padding、alias、循环携带值、分支和请求重排。先比较完整 callable 的 wall time 与关键 predecessor→result 间隔，再回模型/服务量 TTFT/TPOT；局部 fused core 更快也可能拖慢服务。片上超配、晚依赖扩大、编译膨胀或收益不稳时恢复原 region，保留原 ABI 和状态格式，使两种路径可对照。

## 精确来源与限制

[Performance Tuning / L2 tuning rules 2–3](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/performance-tuning.md) 支撑小核合并与大核拆分的两向选择；[Qwen §0.1、§1.5、§2.1](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/optimization.md) 支撑有效 head/padding、mixed root 的形状约束与外部 attention 边界；[DeepSeek §4.3 Collapse L2 submissions](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#43-collapse-l2-submissions) 表明减少 L2 提交未必产生稳态收益。均为候选机制，本卡没有目标服务收益证据。
