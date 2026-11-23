---
id: "opt-reduction-decomposition"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels", "opt-streaming-state", "opt-matrix-mapping", "opt-numerical-equivalence"]
sources: ["https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/paged_attention_pypto.md", "references/artifacts.md#perf-methods"]
tags: ["kernels", "m10", "reduction", "split-merge", "normalization", "axis-mapping"]
---

# 归约分解与轴映射

来源方法编号：M10；原始方法资料的获取和版本登记待后续补充。不同来源的同源重述不构成两份独立性能证据。


## 具体改动与适用算子

改动前，RMSNorm/softmax/statistics或长加权和由单worker串行走完，或沿非连续轴反复小reduce；改动后，按连续tile/worker生成部分状态，再用正确代数merge。另一个有效改动是当完整滑窗已在单tile内时，删除不需要的online rescale/merge状态，直接归约。它和M03的区别：M03控制中间物化与scratch，M10首先解决归约依赖链与映射，二者仅在充分统计量存在时组合。

## 推导与修改步骤

先写归约身份、partial的内容与merge关系：sum是部分和；RMS的sum-of-squares与计数合并后再用原epsilon/除法/sqrt规则；稳定softmax partial需最大值、指数和与weighted numerator，不能只平均各块已归一化输出。映射实际contiguous/strided轴并检查Vector primitive；数据转置成本、额外partial写回与final task要算全。

保留原直接归约作reference，有限试验只取不拆、两个有依据的split数以及单tile特化。每次保证所有partitions覆盖一次且无重叠/漏尾，空partition用身份，final merge等全部writer，buffer下一次覆盖等merge读完。严格顺序或exact-bit合同不能任意树形归约；若必须保序，只能优化load/axis或保持有序chunks，不能靠修改golden获益。split-K原子累加还可能引入不确定顺序，应先核对合同和清零/seed协议。

## 验证、观测与退出

用大数抵消、幅度悬殊、相等值、极值、空输入、全mask、非整块tail和最大长度暴露reassociation；统计error随长度变化而非只给一个小shape。观察最慢partial、merge critical path、partial scratch、MTE重复读、worker利用与完整算子wall。短reduce增加调度与merge常更慢，数据已在一个tile就直接路径；长reduce也可能因过度split稀释每worker有效工作。

若数值不能满足原合同、merge成为新瓶颈或workspace高，就退不拆/更少split，按shape路由而非全局固定split。退出时必须保留公共completion涵盖merge，不能返回某个partial的token。

## 来源与证据范围

原方法M10初始只是机制探索，MLA没有建立其集成收益；后续single-window SWA记录删多余online状态的独立案例，不代表所有长softmax该改成单块。[DeepSeek §1.1、§2.1](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md) 支撑串行reduction替换以及稀疏block跳过后merge仍需保持原顺序的反例；[Page Attention §6、§8–9](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/paged_attention_pypto.md) 支撑有序online状态。目标split数、误差与收益仍待验证。
