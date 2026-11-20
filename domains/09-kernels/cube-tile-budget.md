---
id: "opt-cube-tile-budget"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels", "opt-shared-preprocessing", "opt-selective-fusion", "opt-hardware-pipeline"]
sources: ["https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/cube-tile-tuning.md#read-the-compiler-memory-report-correctly", "references/artifacts.md#perf-methods"]
tags: ["kernels", "m05", "tiling", "mat", "acc", "vec", "pipeline-depth"]
---

# Cube Tile Budget

来源方法编号：M05；原始方法资料的获取和版本登记待后续补充。不同来源的同源重述不构成两份独立性能证据。


## 具体改动与适用算子

改动前，projection/专家 GEMM/attention 共用一组 tile 常数，或只按逻辑张量估资源；改动后，给不同算子、Cube 主计算与 Vector epilogue 独立 tile，按真正同时活跃的物理缓冲和 FIFO 深度选择可行候选。适合已确认存在 padding、tail、Mat/Vec 压力、重复权重读取或 pipeline 不足的热点，不能因为 L0A/B 比例高就默认缩 tile。

## 修改步骤与试验漏斗

写下完整 M/N/K、操作数/累加 dtype、权重连续轴、live weights/accumulators 和 buffering。参考近似 `Acc≈Mtile×Ntile×累加字节×活跃acc数`，Mat 则加 A/B fragments、padding 与 buffering；最终以实际编译 memory report 为准。[Cube Tile Tuning / Read the compiler memory report correctly](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/debug-and-tune/cube-tile-tuning.md#read-the-compiler-memory-report-correctly) 区分 Mat=L1、Acc=L0C、Vec=UB，Left/Right 是编译推导的 L0A/B，不是 DSL-level 优化目标。

第一轮各改一个轴：M 匹配生产专家/请求行分布，N 减重复量化或提高复用，K 权衡连续传输和阶段数，stage 只增加确有独立 buffer 的流水。第二轮把最好的少量候选组合，第三轮到明确资源墙后换另一个维度腾空间。普通 matmul 的 Acc 可能被编译 subtile，`matmul_acc`、PV 与混合消费者不能假设同样退路。更大 Cube tile 配较小 Vector slice 时把整个 C2V FIFO 的 depth、alias readers 和 epilogue scratch 一起预算，最后读者退出前不能归还 slot credit。

## 观测与特有失败

记录 exact build 的 Mat/Acc/Vec 峰值、allocation failure、tail浪费、编译代码尺寸、lost double buffering、MTE传输与完整时间；unroll 增大可能只扩大 live range。A2/A3 的连续传输与 cache-line关系按目标资料计算，不能把某 case K/N 常数带到 A5。固定生产 occupancy 的小/常见/大三类 shape，分别验非整 tile store、packed-scale offset、padding 和活跃区；小测试夹具选择的 M 不可直接代表专家真实行分布。

## 来源、证据与退出

原方法 M05 的初始证据包含 bounded sweep、资源失败和中性结果；后续 N/K 与 normalization/epilogue、较大 Cube/小 Vector 的收益都有 entry/shape 边界，不是统一最优 tile。上述固定 lib 文件补充分析→编译筛选→设备测量顺序。若多个候选在噪声内等价，保留简单配置；超资源或完整 entry 回归时恢复该算子的基线，不把一次失败变成永久禁止某个 tile 的规则。
