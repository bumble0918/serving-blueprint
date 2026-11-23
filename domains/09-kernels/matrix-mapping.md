---
id: "opt-matrix-mapping"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels", "opt-cube-tile-budget", "opt-attention-execution"]
sources: ["https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#11-kill-serial-vector-reductions", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/cube-tile-tuning.md", "references/artifacts.md#perf-methods"]
tags: ["kernels", "m02", "matrix-mapping", "cube", "qk", "pv"]
---

# 矩阵映射

来源方法编号：M02；原始方法资料的获取和版本登记待后续补充。不同来源的同源重述不构成两份独立性能证据。


## before/after 与适用性

改动前，Vector 对每个 head/query/output 逐条做 dot/reduce，反复加载相同 key 或 weight；改动后，把共享操作数的计算组成 QK、PV 或 grouped projection 的矩阵 tile，由 Cube 复用双方操作数。先确认真正 dense 的局部块；极小 batch、稀疏无规律访问或很大的 packing 成本，可能让矩阵化反而更慢。

## 推导与修改

先写原公式的 M/N/K 轴、转置和 scale/累加/输出 dtype，再写改后每个 tile 对应哪些真实行。以 grouped attention 为例，M 是共享 KV 的 query-head/行，N 是历史 key，K 是 head dimension；PV 则更换归约轴，不能复用同一转置直觉。把公共输入只 load 一次，保留原有 rounding 边界，在生成 IR/代码确认使用目标矩阵路径；出现 matmul API 名称不等于硬件实际执行正确的 dtype 模式。

有限试验先比较原 Vector、小矩阵、较宽 M 三项，保持相同输入分布、worker 和输出契约，计 packing/transpose/padding 与后处理完整成本。小的真实行需要物理 padding 时，padding score/value 必须按 masking/identity 规则，不可让虚构 heads 进入 softmax 或输出。逐个试独立 key halves/Vector lane ownership，再组合 Cube tile；原方法 C2A scorer 的三 query 合批单独中性、配两 AIV lane 后才有完整收益，说明“更大 Cube tile”不足以解释改进。

## 验证与观测

检查 head→row 映射、真实 head 的唯一输出、QK 转置方向、PV reduction、非整块行/列和不同 scales；用每行/每头可区分输入避免广播错误被同值掩盖。对比累加精度和归约顺序改变，保持原数值验收，不以矩阵 API 自带容差替换任务合同。观察 Cube 时间、Vector epilogue、MTE packing、padding 比例与完整算子 wall，低 Cube busy 也可能是上游数据未就绪而非矩阵过小。

## 来源、证据与退出

原方法 M02 记录 sparse MLA 的最小行 padding 为案例兼容手段，不能变成所有矩阵的固定行要求。[DeepSeek §1.1 Kill serial vector reductions](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#11-kill-serial-vector-reductions) 支撑从串行 Vector reduction 检查算法映射；[Cube Tile Tuning / Describe every matmul、Read the compiler memory report correctly](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/cube-tile-tuning.md) 支撑实际 M/N/K 与 live resource 审阅。原方法初期只有联合重构结果，未孤立 M02 收益；packing 或误差不满足时保留 Vector 路径并按 shape 路由。
