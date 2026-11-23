# PyPTO Kernel 优化方法目录

本目录按 PyPTO kernel 的瓶颈、机制、编译控制、测量和 profiling 阶段组织方法索引。目录用于根据证据选择方法，不把历史收益、平台常数或某个模型配方当作默认结论。

## 通用流程

```text
冻结 operator 合同
→ 正确稳定的 baseline
→ 从任务调度到 kernel 的 profiling
→ 选择一个机制
→ 受控实现
→ 原边界正确性
→ 原计时合同 A/B
→ 更新瓶颈
```

记录 callable、实际 invocation、所有 case、逻辑和物理 shape、有效行和 offset、dtype、scale、layout/stride、mask、输出、可变状态、设备和拓扑、reference、comparator、容差、编译器和 runtime。baseline 可以是 PyPTO、native 或其他 framework。

性能对比固定输入、初始状态、设备、toolchain、warmup、rounds、计时边界、统计量和准备/回读规则。完整 device entry、Host call、task duration、per-core union、stage window 和 simulator estimate 是不同指标，不能相互替代。

## 方法路由

### 001 任务 trace 和瓶颈分析

热点或 gap 原因未知、局部加速没有改善调用方时使用。先从真实 entry 采集任务 start/end，再按需采集 FIN、dispatch、core、PMU、IR 和 simulator。输出精确 task/source occurrence、关键路径贡献、前置等待、资源证据、下一方法和可证伪预测。

### 002 任务和 worker 粒度

Host submission、AICPU dispatch、短任务或 worker tail 占主导时使用。分别统计 submission、逻辑 SPMD block、物理 worker 和 consumer readiness，调整任务分组、pool、chunk 或 group boundary。保留完成、顺序、尾块、empty input 和错误语义。

### 003 共享预处理

多个 head、query、tile、expert 或 cache epoch 对相同输入和 scale 重复预处理时使用。定义 request/page/head group/expert/quantization group/state epoch 复用键，证明值、mask、scale、rounding、所有权和 lifetime 一致。

### 004 矩阵映射

相关 dot product 共享 operand 且 Cube 有容量时使用。按真实公式推导 M/N/K，保持 reduction、mask、tail、dtype、layout 和输出顺序。检查 packing、padding、Cube/Vector 平衡和生成指令。

### 005 流式状态

score/probability 中间张量造成 GM 流量或 heap 压力且结果存在 sufficient statistic 时使用。先证明 online state 和 merge identity，例如 online softmax 的 max、denominator 和 weighted numerator，再限制 scratch 和尾部处理。

### 006 归约分解

normalization、amax、histogram、softmax 或统计归约串行或 stride 不佳时使用。记录 reduction axis、stride、输出 owner、空输入 identity 和 partial merge。验证数值误差、累加顺序、并行度和尾部。

### 007 选择性融合

相邻阶段交换大 intermediate、重复 load 或付出多次 Cube/Vector handoff 时使用。对比省下的 store/load/launch 与增加的 live storage、同步、ready 延迟、并行度和 fallback。

### 008 Cube tile budget

matmul Cube 利用率低、权重重复流入或 Mat/Acc/Vec 容量受限时使用。以真实 M/N/K、operand layout、dtype、live weight、accumulator、row occupancy 和 pipeline depth 做资源筛选，再做有限 sweep。

### 009 pipeline buffering

GM→L1、L1→L0、Cube、Vector 或 FIXPIPE 串行且有独立工作和片上容量时使用。为每个 tile 画阶段图，定义 slot owner、ready/reuse/finish event、credit、tail drain 和失败回收。不能用增加 buffer 掩盖容量或同步问题。

### 010 Vector lane mapping

Cube 被串行 Vector preparation 喂入、某个 AIV lane 空闲或窄 row loop 未利用物理 lane 时使用。依据实际 AIV row、branch、scale、output shard 和 lane protocol 分配工作，验证跨 lane 顺序和空输入。

### 011 physical layout

权重反复重排、payload/scale 分开搬运或 tiny/strided access 浪费带宽时使用。建立逻辑轴、backing layout、packed width、stride、scale placement 和 alignment 的字节级表，验证 shard、transpose、padding、ABI 和所有 consumer。

### 012 cache bypass

大权重流复用低却污染邻近阶段 L2 时使用。先在真实 caller 估计 reuse window、streamed working set、cache policy 和 coherence，再验证 backend 实际生成 bypass。微基准热 cache 不能代表调用方。

### 013 L2 prefetch

后续阶段 reload-bound，且前面有足够独立计算隐藏 warm 时使用。先核对安装 API、backend、driver、transfer provider 和 target 支持，再选择可复用 set、anchor、scope 和一次 warm。检查自驱逐、额外传输和不同平台。

### 014 native primitive

生成代码包含昂贵的软件 format conversion、scalar sequence 或可由硬件直接执行的路径时使用。固定 format、saturation、rounding、scale group、special value 和 ABI，确认实际 lowering 和设备执行。

### 015 numerical equivalence

宽中间值、重复 cast、division 或软件数值序列占用热点时使用。区分 exact payload/scale 合同和 tolerance-based floating output，证明输入域、rounding、quantization、tie 和误差预算。不能为性能放宽既有门禁。

### 016 dependency graph

false buffer-wide edge、重复 dependency metadata 或 inplace race 造成串行时使用。区分语义数据边、transitive edge、allocator creator/lifetime edge 和 completion edge，只有完整 producer/consumer/ownership 证明后才能减少边。

### 017 early dispatch

consumer handoff gap 明显且 runtime 支持提前 staging 时使用。以同一 rank、device、epoch、occurrence 捕获 producer FIN、consumer dispatch/start 和实际 core placement。early resolve 不能删除真实 wait 或用时间接近代替依赖证明。

### 018 scratch lifetime

重复 dispatch 后 heap reuse 失败，或全局 scratch 拉高 live set 时使用。核对 scope、creator、retention、FIFO retirement、oldest consumer 和异常路径。延迟回收的异步 consumer 必须仍能安全读写。

### 019 runtime capacity

heap、task slot、dependency entry、TensorMap、launch metadata、retirement tail 或 timeout 出现资源压力时使用。定位第一个因果错误，分别记录容量、live set、峰值、等待和 DFX overhead，再缩减对应资源。

### 020 distributed dataflow

目标 operator 本身包含通信且 payload、metadata、wait 或 core holding 成为瓶颈时使用。按 rank、peer、epoch、payload、notify、wait、reduce、completion 建图，批量传输并保持 publication、wait、failure 和 cross-rank ordering。

### 021 exact TopK

长上下文 indexer 的 score、histogram、local selection 或最终排序占主导时使用。固定 K、score dtype、mask/sentinel、NaN、stable tie comparator 和 index order，分块 pipeline 只保留充分候选，逐层验证 exact result。

### 022 active work pruning

capacity 远大于 active rows、稀疏 block 大量无效或某个 size regime 退化时使用。只使用真实 valid offsets、visible lengths 和 valid block count，清理 inactive output/state，按 shape guard 保留 fallback。

### 023 resident inputs

请求指标包含 preparation、binding 或 invocation latency，且不变 weights/inputs 被反复 H2D 时使用。区分 immutable weights、dynamic input、metadata、KV 和 recurrent state，定义 owner、generation、invalidate、failure 和 teardown。device-only 指标不能把它写成 kernel speedup。

### 024 compiler buffer isolation

逻辑独立 tile 因 planner alias 产生 WAR/reuse wait 时使用。匹配 source、shape、dtype、compile options 和 target，追踪 IR、physical allocation、view、reader、writer、event 和 address，证明 allocator-induced hazard 后再调整 planner 控制。

### 025 recurrent state decomposition

scan、gated update 或 speculative state chain 串行化独立 preparation/output，或 chunk boundary 成本显著时使用。先写出真实 `state[i+1] = F(state[i], input[i])`、输出使用的 state snapshot、commit、rollback 和 next-consumer ABI，再分离可并行部分。

## 方法边界

任务粒度属于 002，inactive arithmetic 属于 022。共享计算属于 003，producer/consumer boundary 属于 007。Cube geometry 属于 008，AIV lane 属于 010，时间重叠和 slot protocol 属于 009。layout、cache bypass、prefetch 和 resident input 分别属于 011、012、013、023。graph ordering、early staging、allocation retention 分别属于 016、017、018。通用 reduction 属于 006，exact score/index selection 属于 021。

任何方法都必须回到原始 operator 或 serving 合同验证。compile-only、simulator、单次计时、局部 task sum、历史 commit 结果和另一个模型的收益都不能单独证明当前候选通过。
