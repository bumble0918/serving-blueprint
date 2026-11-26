---
id: "val-layered-precision-verification"
kind: "validation"
status: "complete"
evidence_level: "source-reviewed"
related: ["val-accuracy-evaluation", "val-serving-e2e", "wf-baseline-acceptance"]
tags: ["precision", "kernel", "dataset", "reference", "regression"]
---

# 分层精度验证指导

精度验证要把局部数值等价、模型执行正确性和数据集质量分开验收。上一层失败时，下一层的分数只能作为诊断信息，不能替代上一层的通过。每一层都绑定同一份制品身份：模型源码和提交、权重、配置、tokenizer、工具链版本、设备拓扑、输入或数据集版本，以及 verifier 版本。

建议使用下面的三层晋级链。合同冻结是所有层的前置条件，发布看护贯穿三层，不单独作为一级验收：

```text
合同与独立参考
  → L1 kernel/组件数值正确性
  → L2 模型执行与服务正确性
  → L3 端到端数据集质量
```

## 前置条件：冻结合同和独立参考

在写测试之前记录每个输出的语义、形状、布局、dtype、舍入、量化公式、累加顺序、状态读写和未修改区域。记录支持的动态 `S`、batch、请求数、cache 容量和拓扑；超出范围的输入必须有明确的拒绝结果。

如果测试中有设备参考函数，它可以与 kernel 保持相同的算子顺序和中间 dtype，以解释设备数值；它不能成为唯一的真值来源。对 kernel 或数值变更，至少准备一个独立参考实现或数学参考，并保留其版本和输入转换。这样可以发现 kernel 与设备参考函数共同复制的语义错误。独立参考不是所有 serving 任务的前置设施：纯服务协议、状态生命周期或数据集协议检查可以直接依据冻结合同验收；没有可追溯参考的数值门必须标为 `inconclusive` 或 `unfinished`，不能宣称数值通过。

确定性输入应有 seed。随机 fixture、真实权重抽取和真实激活分布分别记录；不能用随机小张量的通过结果推断真实 checkpoint 的精度。每次运行输出一份 manifest，列出输入 hash、输出 hash、比较器、阈值和工具链身份。

## L1：kernel/组件数值正确性

### 必测矩阵

每个 kernel 至少覆盖：

- 正常值、零值、符号相反值、极值、非整除尾块和空/最小合法尺寸；
- 真实权重与代表性激活，另加固定 seed 的合成输入；
- 所有声明的输入/输出/inout dtype、布局、量化 scale/zero-point 和边界 shape；
- prefill/decode、动态 token 数、不同 batch，以及会改变控制流的稀疏或路由分布；
- 有状态 kernel 的首次调用、连续调用、回滚/取消后调用和新请求隔离。

### 数值规则

比较器必须来自数值合同，不为通过而放宽。浮点窄化默认明确写出 RNE（`rint`）或其他约定；索引和 lane 计算使用确定的截断/向下取整；量化在缩放后的值上按合同舍入。设备参考函数与 kernel 在每一个边界对齐 dtype 和算子顺序，独立参考实现仍用来检查语义。

连续值同时报告 `max_abs`、`max_rel`、rel-L2、cosine 和误差分位数。低幅值或量化输出不要只用逐元素相对误差；先用误差分布选择阈值，再用 `allclose`、比例门或 `ratio_reldiff` 固化 gate。TopK、索引、路由和 EOS 等离散结果要分别检查值、索引、tie 规则和全局位置。

### 首个差异定位

1. 用固定输入快照重放同一失败。
2. 只给少量中间量加 dump tag，按依赖顺序与独立参考比较。
3. 把第一个误差分布显著变坏的中间量定为候选根因；下游误差只作为传播证据。
4. 修复后重新生成 snapshot。改变 dtype、舍入、输入、参考实现或量化合同后，旧 snapshot 失效。

### kernel 看护

提交门禁运行小矩阵和一组真实权重；每日或每次工具链升级运行完整矩阵。保存通过和失败的原始样本、编译产物、设备日志和比较报告。回归看护至少包含：最大误差、rel-L2/cosine、离散结果差异数、状态 hash、未修改区域、耗时和资源。任何阈值变化都必须有数值合同和独立参考的审阅记录。

## L2：模型执行与服务正确性

把多个 kernel 组合成 layer 或 block 后，使用逐输出和逐阶段 reference，至少保留输入、归一化/投影、路由、cache 写入、最终 hidden state 和 logits。需要覆盖 prefill 到 decode 的 handoff，而不是只测孤立的 decode。

有状态路径应做三类调用：

1. 每次从独立初始状态开始的单调用参考；
2. 真实状态续接的多调用序列；
3. 与第 2 类相同输入但重置状态、改变请求顺序或插入空闲 rank 的对照。

每次都比较输出、每个 cache 的已发布行、索引/计数、pool block 集合、状态 fingerprint 和未修改区域。不要只比较最终 logits 或一个整体 hash；hash 还要绑定 shape、dtype、slot/block 映射和发布步。

分布式验收记录 world size、并行组映射、每个 rank 的输入和路由计数、空闲 rank 行为、collective 次数以及证据文件的独立存储位置。多组独立参考、不同路由输入和防覆盖检查应作为单独门；精确计数通过不等于完整模型数值通过。

先做编译/加载和短生成 smoke，再做模型级逐 token 或 teacher-forced 对照（若任务允许），最后检查真实 prefill→decode、batch、chunk、prefix reuse、取消、EOS、sampling 和状态隔离。短生成只证明路径可运行，不能证明模型质量。

每个失败应区分：kernel 数值、权重/量化、cache/状态、tokenizer/template、采样/EOS、调度或服务协议。保留 prompt ID、token IDs、生成文本、finish reason、usage、请求顺序和运行日志；不得通过强制 EOS、改 prompt、换 tokenizer 或放宽 verifier 伪造通过。

## L3：端到端数据集质量

### 固定可比性合同

在跑分前冻结：

- 模型、源码/权重/config/tokenizer 及官方参考版本；
- 数据集名称、版本、split、样本 ID、过滤规则和分母；
- prompt/chat template、system prompt、few-shot、thinking/reasoning 开关和工具调用策略；
- decoding（greedy/temperature/top-p/top-k）、seed、batch/并发、max output、上下文上限、EOS/stop 规则；
- 指标、聚合方式、评分器/judge 模型和评分器版本。

官方分数只有在这些条件相同或差异已量化时才可直接比较。网页或论文中的分数若缺少协议、版本或样本定义，应标为“参考值，不可直接宣称复现”；必要时在本地用官方 evaluator 和同一 checkpoint 重建 control。

### 三阶段运行

1. **校准子集**：固定少量样本，检查模板、tokenizer、停止条件、评分器和 raw prediction；任何协议错误先在此修复。
2. **冻结子集回归**：对候选和 baseline 使用完全相同的样本、顺序和运行合同，输出逐题结果和差异分类。
3. **完整数据集和独立复跑**：在 L1 和 L2 通过后运行完整 split；保留 raw predictions、gold/prediction pair、per-question score、截断/错误清单、汇总分数和运行 manifest。随机评分或 judge 任务至少固定 seed，并在需要时用重复运行或 bootstrap 给出不确定性。

最终报告至少包含 `candidate_score`、`official_score`、`baseline_score`、绝对差、相对差、样本数/分母、置信区间或重复运行范围，以及“协议相同/部分相同/不可比”结论。分数下降时回到逐题结果和 token 级对照定位，不能只调阈值。

## 横向要求：发布看护和独立复验

发布前由独立执行者在冻结 manifest 上重跑关键 kernel、一次状态续接、一次真实服务 smoke 和完整数据集的最小复验。发布后持续记录同一 verifier 的分数、错误率、EOS/截断率、离散输出差异和资源变化。源码、权重、环境、tokenizer、数据集或 verifier 任一变化，都要重新判断哪些层级失效；旧 artifact 分数不能替代新制品评测。

## 适用范围和证据边界

本指导定义通用验收边界，不预设某个模型、设备、量化方案、数据集或误差阈值。具体任务应在合同中补充适用的输入范围、参考实现、比较器和门槛。案例只能说明证据如何组织，不能把案例结果推广为通用能力。

组件通过、可读文本、计数通过或观测审计通过，都不能单独升级为完整模型或 serving 数据集通过。

## 证据状态

每层使用 `accepted`、`rejected`、`rolled-back`、`inconclusive` 或 `unfinished`。编译成功、文本可读、单次 EOS、局部计数或完整数据集分数，都不能单独升级其他层级。历史案例按日期、源码版本和证据范围引用；案例结果不能推广成通用阈值。
