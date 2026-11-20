# PyPTO Kernel 优化领域

本目录保存 PyPTO operator 的机制卡。每张卡包含适用条件、观察事实、候选动作、代价、正确性风险、验证和退出条件。

## 选择方法

1. 先读 [Kernel 瓶颈诊断](../../diagnostics/kernel-bottleneck.md)。
2. 再按触发证据选择优化卡。卡片以方法名命名，保留编号供历史记录引用。
3. 使用当前任务的 PyPTO、Simpler、PTOAS、硬件和 runtime 复核 API 与能力。
4. 在原始 operator 或 serving 合同上验证，保留失败、无收益和不适用结果。

| 方法 | 领域卡 |
| --- | --- |
| 001 trace bottleneck | [Kernel 瓶颈诊断](../../diagnostics/kernel-bottleneck.md) |
| 002 task granularity | [M04](task-granularity.md) |
| 003 shared preprocessing | [M01](shared-preprocessing.md) |
| 004 matrix mapping | [M02](matrix-mapping.md) |
| 005 streaming state | [M03](streaming-state.md) |
| 006 reduction decomposition | [M10](reduction-decomposition.md) |
| 007 selective fusion | [M09](selective-fusion.md) |
| 008 Cube tile budget | [M05](cube-tile-budget.md) |
| 009 pipeline buffering | [hardware-pipeline.md](hardware-pipeline.md) |
| 010 Vector lane mapping | [M11](vector-lane-mapping.md) |
| 011 physical layout | [M07](physical-layout.md) |
| 012 cache bypass | [M12](cache-bypass.md) |
| 013 L2 prefetch | [M13](l2-prefetch.md) |
| 014 native primitives | [M06](native-primitives.md) |
| 015 numerical equivalence | [M08](numerical-equivalence.md) |
| 016 dependency graph | [M14](dependency-graph.md) |
| 017 early dispatch | [M15](early-dispatch.md) |
| 018 scratch lifetime | [M16](scratch-lifetime.md) |
| 019 runtime capacity | [M17](runtime-capacity.md) |
| 020 distributed dataflow | [M18](distributed-dataflow.md) |
| 021 exact TopK | [M19](exact-topk.md) |
| 022 active work pruning | [M20](active-work-pruning.md) |
| 023 resident inputs | [M21](resident-inputs.md) |
| 024 compiler buffer isolation | [M22](compiler-buffer-isolation.md) |
| 025 recurrent state decomposition | [M23](recurrent-state-decomposition.md) |

[算子实现选择与 ABI](operator-dispatch.md) 说明多实现能力分派。[M24 编译控制](compiler-controls.md) 说明如何检查生成产物，[M25 算子接入与回退](operator-integration-and-fallback.md) 补充服务调用和回退验证。跨目录路由见 [Kernel 优化方法目录](../../references/kernel-optimization-catalog.md)。
