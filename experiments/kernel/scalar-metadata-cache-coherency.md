# 设备端标量元数据缓存一致性与尾块填充

## 触发条件

在多 chunk 长 Prefill、前缀缓存命中后的未对齐尾块，或反复复用同一 ring-heap 空间的长时运行中，偶发出现 `NaN` 或非法 logits，且通常只出现在单 rank、某一层或最后一块部分 chunk 上；独立算子测试和无历史短输入（`pos=0`）往往全部通过。检查图中是否存在由设备端 Kernel 通过 `pl.write` 或 `TSTORE` 写入缓冲、再由下游消费者在 `pl.spmd` 内通过标量 `pl.read` 读取的元数据（如分块偏移、有效行长、tile 索引、贪心或验证汇总表），以及动态 `valid_shape` 的 Tile 是否在 `fillpad` 之前经过了会丢失有效形状的变换。 [Serving 正确性与状态诊断](../../diagnostics/accuracy-state.md) · [提前派发](../../skills/opt-pypto-kernel/017-early-dispatch/SKILL.md)

## 对照设计

1. 在触发非法 logits 的路径上加入只读现场转储（不改模型图、不触发重编译），同时采集各 rank 的输出非有限行索引、各层 recurrent/conv 状态和各层 KV 末页，先定位首次出现 `NaN` 的精确层、rank 与行区间，区分是全注意力、线性状态还是下游归约引入，并确认是否仅落在部分尾块。
2. 构造高命中率的短时压力复现：先执行连续满块 Prefill 将各核私有标量数据缓存（L1 D-Cache）在复用地址上填满满块元数据，再连续发送大量共享前缀的短尾块请求（覆盖多种非对齐 `actual % chunk_size` 长度），将长时基准中偶发的故障压缩到分钟级稳定复现。
3. 检查生产者与消费者生成代码中的 `dcci` 位置与运行时 early-dispatch 门控顺序。在每个通过标量 `pl.read` 消费设备端写入缓冲的 Kernel 入口（混合 AIC/AIV 核需覆盖两侧）显式加入 `pl.system.cacheinvalid()`，并将依赖动态 `valid_shape` 的 `pl.fillpad` 移至 `pl.tile.transpose` 之前。确认生成代码中已落盘 `dcci` 后，先后通过压力复现和完整长时在线基准验证零错误。

## 观察与判断

在关闭标量自动 `dcci` 插桩且运行时启用 early-dispatch 时，被前置依赖门控的消费者任务可能在生产者完成前执行调度侧的初始缓存失效，并在门控放行后依赖 Kernel 自身完成输入失效。若消费者缺少 `pl.system.cacheinvalid()`，标量 `pl.read` 可能读到上一轮满块遗留在私有 L1 D-Cache 中的陈旧值（例如将尾块有效长度误读为满块长度），导致 `TLOAD` 越界读入未初始化内存并引发 `NaN`。由于满块与陈旧值一致，该缺陷只在“满块后接短尾块且调度到持有旧缓存行的物理核”时随机暴露。

此外，`pl.tile.transpose` 等片上变换可能将动态 `valid_shape` 重置为物理满形状，使紧随其后的 `pl.fillpad` 退化为空操作；此前未暴露常是因为 UB 地址复用偶然沿用了前序零填充。涉及动态尾块时应先显式零填充，再执行转置或其他布局变换。

在标量元数据消费者入口调用一次 `pl.system.cacheinvalid()`（或改为通过 MTE2 `pl.load` 整块搬入片上再 `pl.tile.read`）几乎无性能开销，应作为跨 Kernel 设备端标量交接的默认检查项。修复后需经“满块热身污染缓存 → 高频非对齐尾块压测 → 全时长并发在线基准”逐级确认。 [依赖图](../../skills/opt-pypto-kernel/016-dependency-graph/SKILL.md) · [数值等价](../../skills/opt-pypto-kernel/015-numerical-equivalence/SKILL.md)
