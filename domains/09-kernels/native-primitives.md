---
id: "opt-native-primitives"
kind: "optimization"
status: "linked"
evidence_level: "hypothesis"
reviewed_on: "2026-11-05"
owner_role: "serving-optimization-maintainers"
related: ["dom-kernels", "opt-physical-layout", "opt-numerical-equivalence", "opt-operator-dispatch"]
sources: ["https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/fp4.md", "references/artifacts.md#perf-methods"]
tags: ["kernels", "m06", "native-primitive", "fp4", "alias", "cast"]
---

# 受支持的硬件原语与数值表示

来源方法编号：M06；原始方法资料的获取和版本登记待后续补充。不同来源的同源重述不构成两份独立性能证据。


## before/after 与候选

改动前，低位 decode/quant、arange 或算术由软件小操作串完成；改动后，把正确数值格式、alias 或显式 workspace 交给编译器，选择实际支持的 native path。适用格式转换、量化与可证明等价的算术替换。硬件有指令、DSL有dtype名、特定 gather/view/offset 可组合、目标 runner 接入，是四种不同证据，不能相互替代。

## 检查支持与修改

先区分 bit-preserving alias 和 numeric cast：byte载荷以编码格式解释不会改变位，cast才生成新值。packed FP4 要列 carrier形状、逻辑值数、byte stride、nibble顺序及数值format。[Packed FP4 / Type and unit contract、Operator support on Ascend950](https://github.com/hw-native-sys/pypto/blob/15b212fcb69fc5133a2b288fc2f07637653c1daa/docs/en/dev/fp4.md) 的该 pin 以 byte carriers 计shape/offset，A2/A3 packed FP4 execution 不支持，native packed `matmul_mx` 也未在 pinned PTOAS geometry 中支持。ZIP 方法中后来 native FP4 indexer 的收益依赖 compiler patches，不能抹掉此版本能力限制。

先用独立解码参考和小 compiled probe 检验两行、非零GM offset、部分valid与格式极值，再检查 IR/assembly是否是期望TCVT/quant/native模式；错误control的性能必须丢弃。保留公共输入/输出ABI，只改变内部tile表示。native-vs-DSL 诊断保持相同tile、worker、rounding，额外workspace、转换与储存成本并入完整entry；不能把native微基准快推成纯DSL最终路径收益。

## 特定试验与验收

优先选一个真实热点：软件FP4 decode对native转换，或`tile.arange`原有overload对显式scratch路径。后一机会在原方法的A5特定tooling存在，必须重新审阅目标overload、alignment和live range，不能假设任意临时参数都会快。power-of-two scale 的DIV→乘reciprocal属于算术替换，要证明指数域、subnormal与公共量化边界；CPU IEEE相等不能替代native等价。

观测格式转换数、所发指令、Vec峰值、临时workspace、native control与完整算子时间。检查正负零、饱和、NaN/Inf合同与多行拷贝，别用torch把原始byte当浮点golden。失败就保留软件/受支持格式路径，禁止靠未声明view或偷偷改ABI使其编译。

## 来源与证据范围

原方法 M06 初始仅 conversion-stage 对比和接入阻塞，后续精确device转换/局部完整entry证据均有版本边界；某native模式满足精度但完整模型中性也被保留。上述固定PyPTO类型/支持表是实现事实，本卡迁移与收益仍为假设。
