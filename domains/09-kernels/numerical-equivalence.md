---
id: "opt-numerical-equivalence"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels", "opt-native-primitives", "opt-quantization"]
sources: ["https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/fp4.md#numerical-cast-constraints", "https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#keep-the-goldens-computation-order-identical-to-the-kernels", "references/artifacts.md#perf-methods"]
tags: ["kernels", "m08", "precision", "rounding", "subnormal", "numerical-contract"]
---

# 数值等价与精度缩减

来源方法编号：M08；原始方法资料的获取和版本登记待后续补充。不同来源的同源重述不构成两份独立性能证据。


## 具体改动与适用算子

改动前，dequant或Vector中间量先扩成FP32再cast，重复舍入和buffer流量；改动后，仅在能证明输出合同保持时使用较窄中间表示、删冗余cast或改等价算术。适用低位格式decode、量化epilogue和转换密集elementwise；矩阵累加、长归约、RMS/softmax不能因为输入低位就顺手缩精度。

## 论证与修改步骤

列出输入可表示域、每个乘加的累加dtype、rounding位置、overflow/subnormal/NaN/Inf行为和公共输出边界。若域小，先枚举全部finite编码与符号组合再测性能；原方法中 E2M1×finite E4M3 乘积恰能FP16精确表示，是该格式乘积的事实，不推广到任意FP8/BF16或累加和。FP32→BF16→目标低位可能双舍入；只有显式合同就允许保留这一中间边界，否则不得因工具链需要而悄悄插入。

从原acceptance和独立reference起，先只改变一个cast/中间dtype，证明误差/精确性再看IR、转换数和Vec资源，随后比较完整算子；若两个benchmark arm都缺同一正确性修复，先把修复同等应用并标明新baseline，不能把纠错算作优化。数值策略改版时检查shared helper和inline copies，golden更新不代表所有device quantizer已更新。

## 特有验证与观测

测试signed zero、finite extrema、subnormals、ties、阈值两侧、饱和和合同要求的特殊值。对DIV→reciprocal-MUL，即使dtype未变也要做同样证明：内部FP32可不相等，必须论证差值不跨公共量化阈值；power-of-two在CPU精确不证明设备不同指令的subnormal策略一样。对归约/累加单独检查reassociation，不能用elementwise exhaustive证据替代。

记录转换与缓冲字节、Vec峰值、每个公共rounding边界差异、完整模型质量和服务时间；低精度可能带来新unpack/scale成本，内存下降不等于加速。不满足原合同就恢复宽路径或作为另一个明确质量策略审批，不能修改golden/容差让它“通过”。

## 来源与证据范围

原方法M08初始有独立format正确性及集成使用，未隔离总延迟贡献，后续OCP迁移与native DIV/MUL反例只支撑各自域。[Packed FP4 / Numerical cast constraints](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/fp4.md#numerical-cast-constraints) 明确更宽source经BF16可能双舍入而被拒；[DeepSeek §0 Keep the golden computation order](https://github.com/hw-native-sys/pypto-lib/blob/ec58b8ad7454b321f379260e95a0ae4431a5ae57/docs/models/deepseek_v4_flash_mtp/decode_optimization.md#keep-the-goldens-computation-order-identical-to-the-kernels) 支撑逐operator保持计算顺序/精度。目标优化收益没有设备证据。
