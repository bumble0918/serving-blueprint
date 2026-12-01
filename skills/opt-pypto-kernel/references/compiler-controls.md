# Compiler and Runtime Controls Without a Repository Runner

These are conditional PyPTO mechanisms, not a mandatory sweep or a promise that a particular installed version supports every spelling. Inspect the actual import origin, API signatures, target backend and generated results before editing. Preserve the complete existing execution configuration when changing one field; do not accidentally reset devices, execution mode or validation.

## Verify four separate claims

An API can import, compile, reach the backend and improve the original operator. These are four different evidence levels. Check pass/final code and real execution rather than treating an accepted keyword as proof of an effect. Parameter defaults and legacy flags can be ignored by nested specializations or modern planners; inspect the specialized path.

## Cache and prefetch

For supported cache-policy declarations, scope-wide implicit reads and explicit load overrides may have different precedence. Place a declaration in a real device scope and verify the actual load/address path. A backend may accept bypass yet leave accesses unchanged, or a driver may lack the uncached alias. Maintain the no-concurrent-write/coherence contract including aliases.

For SDMA-style optional cache warming, check provider and target support, flat contiguous static-region requirements, context lifetime and sufficient lead time. A manually retained worker may need its transfer provider enabled. Account for concurrent communication/SDMA bandwidth and total L2 working set. Delete the warm as a correctness control: normal numerical results must remain valid if the hint is absent/late.

## Planner, named allocation and buffering

Different planners can perform frontend address assignment, cost-aware reuse or delegate placement to a later compiler. Inspect the selected configuration and actual allocation/synchronization output; report names are not interchangeable across planners. A disabled legacy double-buffer flag need not change generated code.

Use [024](../024-compiler-buffer-isolation/SKILL.md) when independent logical values are forced to share physical storage. Distinct named allocations can preserve isolation and consume extra capacity; same names can intentionally share storage. Bind aliases/inplace results to their real source allocation. Unsupported explicit slot forms are compiler constraints, not permission to overlap live values in one slot.

A ring or `pl.pipeline` request does not guarantee reordered code or real overlap. Check actual trip count, first-K placement, generated buffer replication, waits and hardware timeline. If one reduction partition fits in the first block, later pipeline iterations may not execute.

## Cross-core depth and AIV ownership

Where supported, global transfer-ring depth and local consumer-FIFO depth can be separate controls, such as `cross_core_slot(slot_num=..., local_slot_num=...)`. Verify the actual signature/backend before use; some targets reject the explicit local argument. Local capacity must cover all simultaneously live popped tiles and aliases, not only nominal pipeline depth.

Split direction and slot depth are independent. An explicit two-AIV region with no automatic split executes its whole body on each lane; use the lane ID for disjoint useful work. Keep Cube work and whole-group barriers in a valid owning region. Explicit cross-region shard/gather bridges need compatible split modes; a no-split gather is not a general reduction of two different lane values. Inspect physical launch and both branch outputs, not only a compiled lane index.

## Predication and in-kernel barriers

Predicating a truly empty task can save physical work while still requiring logical completion bookkeeping. Supported launch forms and predicate expressions vary by revision. Confirm that a gate's writer is ordered before evaluation, and test false/true/empty paths plus downstream fan-in. Do not use an unsupported arithmetic expression as a gate or omit semantically required empty-owner communication.

A whole-core in-kernel barrier can reduce scheduler round trips but requires its actual participants to be resident together. Query available compatible resources and validate synchronized launch geometry; multiple waves entering a hard barrier can deadlock even when total block count looks reasonable. A soft polling barrier can support a subset only with a correct participant count, independently owned initialized workspace, epochs and progress.

Arrival at a barrier does not prove asynchronous stores completed or that GM caches are coherent. Use the selected runtime/ISA's supported publication, fence and invalidation sequence. A region-based invalidation may cover only its base cache line; do not infer whole-tensor coherence from the argument's shape. Isolate one proven handoff and validate repeated calls before using the barrier to replace task edges.

## Per-pass compilation and JIT reuse

Use [the profiling playbook](profiling-playbook.md#compare-per-pass-ir-and-final-lowering) to identify where a source change is removed or where layout/storage/synchronization first changes. Specialization, lowering, snapshot dumping, assembly and execution prove different things. Preserve final raw ABI and lazy dispatch-loader identity; a metadata-cache hit alone need not exercise the native loader.

Persistent JIT cache can improve experiment/build turnaround. Use only the installed compiler's documented cache configuration and inspect its real hit/build/forced-rebuild counters. A configured cache directory may not enable the cache. An explicit diagnostic build/output request can deliberately bypass reuse. Source, specialization, layout, platform, options and toolchain identity must be part of a valid key.

JIT reuse changes startup/build cost, L2 policy changes device memory access, on-chip reuse changes buffer lifetime, and request/prefix reuse changes the computation. Keep these layers separate and never report a compile-cache hit as faster operator execution.

## Scope and resource retirement

Inspect generated scopes from the outer caller through inline helpers and automatic materialization. Sibling scopes can share a ring; deeper nesting can fold into one ring on some runtimes. Disabling a helper's automatic scope insertion alone need not change actual placement. AUTO scope still tracks dependencies; a manual-dependency scope changes a different contract.

Inspect the oldest retained allocation, scope-release status and final consumers before resizing resource pools. A boundary high-water estimate is not an instantaneous peak, and a scope close does not guarantee immediate FIFO reclamation. Archive stateful diagnostic outputs before the next invocation can overwrite them and restore a valid state after partial failure.
