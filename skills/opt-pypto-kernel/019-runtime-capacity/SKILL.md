---
name: 019-runtime-capacity
description: Diagnose PyPTO kernel heap, task, dependency or launch-capacity pressure before applying a targeted live-set or scheduling optimization.
---

# Reduce Runtime Live-Set and Metadata Pressure

## Use when

Large or repeated workloads hit capacity limits, long retirement tails, or timeouts with resource-pressure evidence.

## Procedure

1. Identify the first causal error, not the final empty-output assertion. Record per-ring GM heap peaks, task slots, dependency entries, TensorMap metadata, launch fields and DFX overhead separately.
2. Use the current runtime's scope/heap stats interface after reading its local guide. Match each peak to the relevant rank, scope and repeated dispatch sequence.
3. For heap pressure, remove unused full-size intermediates, allocate active-sized scratch and localize lifetime with 018. For task pressure, use bounded/coarser scheduling with 002. For dependency pressure, prove redundant edges with 016.
4. Inspect generated block-count widths and runtime limits before launching huge logical grids. Bound workers and stride through work without losing tail coverage.
5. Separate normal execution from DFX capture: a shape may run correctly while profiling exhausts a different resource. Reduce diagnostic scope without silently shrinking the production correctness case.
6. Verify retirement over repeated layers/requests and report peak plus remaining headroom. Increasing all rings can mask a lifetime leak or merely move the next limit.

## First experiment: measure one pool before resizing it

If the selected runtime supports scope/resource statistics, enable them through its actual diagnostic configuration while preserving all other settings. Execute the original workload; compile-only cannot collect runtime samples. Locate that invocation's real output and inspect schema version, dropped/fatal status and effective capacities before interpreting counters.

For a runtime exposing monotonic allocation/reclamation head/tail counters with compatible units, matching begin/end samples can distinguish:

```text
scope allocation throughput = end.head - begin.head
exit occupancy              = end.head - end.tail
scope pressure upper bound  = end.head - begin.tail
```

These equations apply only after verifying the actual counter schema and units. The last value includes entry backlog and can exceed capacity for a streaming scope; it is not an instantaneous live peak. Account for wrapped counters before subtracting. Resolve which capacities are global, per ring or per device from the selected runtime; do not carry that topology over from an example.

**Expected signal:** the measured exhausted pool gains headroom and repeated dispatches retire. **Counterevidence:** only allocation throughput changes, the override never lands, or a different pool remains exhausted. See [dependency and live-set controls](../references/history-lessons.md#dependency-and-live-set-controls).

## Correctness and validation

Archive every invocation before the next can overwrite its counters. A scope may close while the oldest allocation remains pinned by incomplete consumers; inspect FIFO head progress, not only the allocation that finally fails. An allocator no-progress timeout does not by itself prove a permanent deadlock. Do not replay a partially mutated failed state unchanged.

Test maximum intended capacity, inactive ranks, mixed occupancy and repeated reuse. A heap improvement does not prove dependency safety or lower latency. Label capacity/headroom results separately from measured time changes.

## Scope and related skills

This is a PyPTO operator resource-diagnosis support skill. Use it for allocation pressure, stalls or retirement that affect the requested workload; implementation mechanisms remain in 002, 016 and 018. Headroom or correctness alone is not a measured speedup, and this does not authorize global runtime reconfiguration. Select related skills through [the index](../index.md) and use [the parent measurement protocol](../SKILL.md).

## Evidence

S1 A2/A3 heap/dependency-pool cases; S3 ring-heap guide; commit [22304906](https://github.com/hw-native-sys/pypto-lib/commit/22304906fc090dcfbffc7411cd52e00571bea90b) bounds live sets and launch counts without establishing a latency speedup. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
