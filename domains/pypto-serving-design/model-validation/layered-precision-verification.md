# 分层精度验证方法

## 1. 冻结精度合同和独立参考

在测试前记录每个输出的语义、形状、布局、dtype、舍入规则、量化公式、累加顺序、状态读写范围和不应修改的区域。记录支持的动态 batch、token 数、cache 容量、请求数、并行拓扑和执行入口。超出范围的输入必须有明确的拒绝结果。

设备参考函数可以使用与 PyPTO 程序相同的算子顺序和中间 dtype 来解释设备数值，但不能成为唯一真值来源。算子或数值变更至少保留一个独立的数学参考或独立实现，并记录输入转换和版本。服务协议、状态生命周期和数据集协议可以依据冻结合同验收，数值门如果没有可追溯参考则标记为 `inconclusive` 或 `unfinished`。

确定性输入记录 seed。随机 fixture、真实权重抽样和真实激活分布分别记录。不能用随机小张量的通过结果推断真实 checkpoint 的精度。每次运行输出 manifest，列出输入摘要、输出摘要、比较器、阈值和工具链身份。

## 2. L1 组件与算子数值正确性

### 测试矩阵

每个 PyPTO kernel 或组件至少覆盖以下输入。

- 正常值、零值、正负相反值、极值、非整除尾块和最小合法尺寸。
- 真实权重与代表性激活，以及固定 seed 的合成输入。
- 所有声明的输入、输出和 inout dtype、布局、量化 scale、zero-point 和边界 shape。
- prefill、decode、动态 token 数、不同 batch，以及会改变控制流的稀疏或路由分布。
- 有状态组件的首次调用、连续调用、取消或回滚后的调用和新请求隔离。

### 比较规则

比较器由数值合同定义。浮点窄化明确写出 RNE 或其他舍入约定。索引和 lane 计算明确写出截断或向下取整。量化在缩放后的值上按合同舍入。设备参考函数与 kernel 对齐 dtype、算子顺序和量化边界，独立参考负责检查语义。

连续值同时报告 `max_abs`、`max_rel`、relative L2、cosine 和误差分位数。低幅值或量化输出不能只使用逐元素相对误差。TopK、索引、专家路由和 EOS 等离散结果分别比较值、索引、tie 规则和全局位置。

比较结果至少包含以下内容。

```json
{
  "input_digest": "...",
  "reference_digest": "...",
  "candidate_digest": "...",
  "shape": ["..."],
  "dtype": "...",
  "max_abs": 0.0,
  "max_rel": 0.0,
  "discrete_mismatch_count": 0,
  "state_digest": "...",
  "comparator": "...",
  "threshold": "..."
}
```

### 首个差异定位

1. 用固定输入快照重放失败。
2. 只给少量中间量添加 dump 标记，按依赖顺序与独立参考比较。
3. 将第一个误差分布显著变坏的中间量作为候选根因。下游误差只作为传播证据。
4. 修改 dtype、舍入、输入、参考实现或量化合同后重新生成 snapshot，旧 snapshot 不再作为通过证据。

提交门禁运行小矩阵和一组真实权重。工具链升级或编译器变更时运行完整矩阵。保存通过和失败的原始样本、编译产物、设备日志和比较报告。阈值变化必须有数值合同和独立参考的审阅记录。

## 3. L2 PyPTO 整网、状态和服务执行正确性

将多个组件组合为 layer 或 block 后，使用逐输出或逐阶段 reference。至少保留输入、归一化或投影、路由、cache 写入、最终 hidden state 和 logits。必须覆盖 prefill 到 decode 的 handoff，不能只验证孤立 decode。

按照 [模型 ABI](../model-integration/model-abi.md) 和 [ModelRunner](../model-integration/model-runner.md) 的映射检查 token 行、有效输出行、页表、状态槽、rank 归属和提交边界。用同一个 PyPTO ABI 分别验证同步执行和异步执行。异步路径必须与同步路径比较 token、结束原因、状态 fingerprint 和资源回收结果。

有状态路径至少做三类调用。

1. 每次从独立初始状态开始的单调用参考。
2. 真实状态续接的多调用序列。
3. 相同输入但重置状态、改变请求顺序或插入空闲 rank 的对照。

每次比较输出、已发布 cache 行、索引和计数、pool block 集合、状态 fingerprint 和不应修改的区域。不要只比较最终 logits 或一个整体 hash。hash 还要绑定 shape、dtype、slot 或 block 映射和发布步。

分布式验收记录 world size、并行组映射、每个 rank 的输入和路由计数、空闲 rank 行为、collective 次数以及证据文件位置。多组独立参考、不同路由输入和防覆盖检查作为独立门禁。精确计数通过不能替代完整模型数值通过。

执行顺序应覆盖以下路径。

1. 先做编译、加载和短生成 smoke，确认真实权重和 ABI 可达。
2. 再做逐 token 或 teacher-forced 对照，视任务是否支持而定。
3. 最后验证真实 prefill 到 decode、不同 batch、chunk、prefix reuse、取消、EOS、sampling 和状态隔离。

每个失败区分 kernel 数值、权重或量化、cache 或状态、tokenizer 或模板、采样或 EOS、调度和服务协议。保留 prompt ID、token IDs、生成文本、finish reason、usage、请求顺序和运行日志。不能通过强制 EOS、修改 prompt、替换 tokenizer 或放宽 verifier 获得通过。

## 4. L3 完整数据集质量

正式 serving 数据集验收推荐 [AISBench](https://github.com/AISBench/benchmark)；开发阶段的固定小子集或自定义数据集回归可使用 [EvalScope](https://github.com/modelscope/evalscope)。优先复用模型或数据集官方评测程序。工具是可替换的执行器，不是本方法的硬依赖；记录工具版本、配置和运行参数，保持数据集、模板、sampling、评分器和目标协议一致。不同工具的模板、后处理和指标实现可能不同，分数不能直接横向比较。

### 固定可比性合同

运行数据集评测前冻结模型、源码和权重、config、tokenizer、数据集名称、版本、split、样本 ID、过滤规则、分母、prompt 和 chat template、system prompt、few-shot、thinking 或 reasoning 开关、sampling、seed、max output、上下文上限、EOS 和 stop 规则、指标、聚合方式、评分器版本和阈值。

官方分数只有在协议相同或差异已经量化时才能直接比较。缺少协议、版本或样本定义的公开分数只能作为参考值。必要时使用同一 checkpoint 和官方 evaluator 建立本地 control。

### 运行阶段

1. **校准用例**。用少量固定样本确认 tokenizer、模板、停止条件、评分器和 raw prediction。校准用例只用于修复协议问题，不作为最终精度门禁。
2. **候选与基线对照**。使用同一份样本 manifest、顺序、并发、采样和评分合同，输出逐题结果和差异分类。
3. **完整 split**。在 L1 和 L2 通过后运行输入指定的完整 split，保留 raw predictions、gold/prediction pair、逐题评分、截断和错误清单、汇总分数及运行 manifest。

准确率结果必须满足 `validation/accuracy/README.md` 中的完整覆盖要求。至少报告 candidate score、baseline score、阈值、分母、request errors、截断数量、候选与基线的绝对差和相对差，以及协议是否可比。分数下降时回到逐题和 token 级对照定位，不能只调整阈值。

## 5. 发布看护和独立复验

发布前由独立执行者在冻结 manifest 上重跑关键组件、一次状态续接、一次真实服务 smoke 和完整数据集的最小复验。发布后持续记录同一 verifier 的分数、错误率、EOS 或截断率、离散输出差异和资源变化。

源码、权重、环境、tokenizer、数据集或 verifier 任一变化，都要重新判断哪些层级失效。旧 artifact 分数不能替代新制品评测。模型精度门通过后，仍需由 serving 特性、性能和独立交付验证完成最终验收。

## 6. 结果状态和证据边界

组件通过、整网可运行、文本可读、计数通过、单次 EOS 或完整数据集分数，都不能单独升级其他层级。每一层分别记录 `accepted`、`rejected`、`rolled-back`、`inconclusive` 或 `unfinished`，并保留原始输入、输出和比较报告。

这份方法定义通用精度验收边界，不预设某个模型、设备、量化方案、数据集或误差阈值。具体任务在输入合同中补充适用范围、独立参考、比较器和门槛。
