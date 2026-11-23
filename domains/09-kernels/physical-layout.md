---
id: "opt-physical-layout"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels", "opt-native-primitives", "opt-shared-preprocessing", "opt-operator-dispatch"]
sources: ["https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/fp4.md", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/paged_attention_pypto.md", "references/artifacts.md#perf-methods"]
tags: ["kernels", "m07", "layout", "stride", "packed", "valid-shape"]
---

# 物理布局、有效范围与步长单位

来源方法编号：M07；原始方法资料的获取和版本登记待后续补充。不同来源的同源重述不构成两份独立性能证据。


## 具体改动与适用性

改动前，把padded/packed张量按逻辑shape直接flatten/reshape，或者slice后丢掉physical pitch；改动后，显式保留真实stride与单位，必要时先compact再改变解释。它首先是正确性机制，也能避免重复transpose/错误packing。适用KV packed rows、MX scales、quant payload、跨group view与非零partition，不应为了“更dense”擅自改变公开ABI。

## 地址图与修改步骤

对每个边界写表：逻辑维、物理维、valid extent、row pitch、base offset、offset单位、consumer layout。教学例：逻辑两行各3列但物理pitch为4，第二行起点是4而不是3；这只是地址示意，真实单位须由dtype/ABI决定。shape相等或总byte相等不能证明映射相等。先检查lowered view实际传入的descriptor，再用显式stride的视图；不受支持则load到dense tile或compact输出后reshape，并计入这次拷贝。

packed row可在合法时先reinterpret完整dense backing，再crop字段并保留pitch，转换到compact输出后flatten；不能先截短逻辑列再假定余下数据dense。独立packed groups须先按group切连续raw backing，再apply该group的local matrix layout；全局view可能把group轴挤进硬件block轴，即使shape/bytes看似完全一致也错。FP4 alias与numeric cast的单位尤其不能混，carrier和逻辑值的维度扩缩发生在数值转换处。

## 有限试验与观测

先构造不少于两行、每行每group不同的marker，覆盖非零row/col offset、cropped columns、packed leading stride和部分tail。padding放sentinel，输出未写区也放不同sentinel，独立按地址公式逐byte或逐值核对；全零/常数输入不能证明layout正确。正例通过后，比较保留stride、显式compact、producer直接输出private layout三个候选的完整时间和scratch，避免只量consumer节省。

## 来源、证据与退出

原方法M07有独立layout/format正确性证据并用于已验证实现，但没有隔离出的总延迟贡献；packed-group错误与修正是适用反例。[Packed FP4 / Decode a UINT8 carrier through a UB alias、Numerical cast constraints](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/fp4.md) 支撑GM非零offset与UB零start_offset、address-backed/static storage的区别，并明确某些packed reshape/transpose不支持。[Page Attention §2.3](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/qwen3_14b/paged_attention_pypto.md) 说明reshape只是descriptor，不是搬运。无法证明地址图或目标layout不支持时用已验证compact/原实现，不能靠放宽数值容差掩盖错行。
