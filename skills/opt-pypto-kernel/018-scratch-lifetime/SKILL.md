---
name: 018-scratch-lifetime
description: Reduce PyPTO kernel scratch live sets with correct scope ownership and retention when asynchronous consumers delay retirement.
---

# Bound Scratch Lifetime with Correct Retention

## Use when

An ordered graph fails after repeated dispatches or heap reuse, or globally allocated scratch inflates the live set.

## Procedure

1. Record the actual runtime reclamation model, scope configuration and first failing dispatch. A runtime that retains the full arena until completion needs a different explanation than premature reuse.
2. For each suspect buffer list backing allocation creator, aliases, views, writers, all readers, owning scope and scope release point. Latest writer and allocation creator may differ.
3. Audit execution ordering and creator retention independently. A path through a completed writer or dummy join does not necessarily retain the allocator.
4. Move temporary allocations into the smallest legitimate sublayer/chunk scope so completed work can retire. Export outputs and completion explicitly when they outlive that scope.
5. If a manual region lacks a lifetime contract, compare a narrow automatic-retention scope repair, such as `pl.scope()` where supported, while preserving explicit dependencies and other settings. Verify the installed scope-nesting rules: some implementations reject AUTO inside MANUAL. Inspect inline parents and convert only the smallest legal enclosing region.
6. Reinspect edge sources (`creator`, `tensormap`, `explicit`) and generated scope modes. Tensor-specific opt-outs remain active. If AUTO adds ordering too, do not claim a retention-only causal experiment.
7. Check repeated cold/chunked/epoch reuse, numerical state, resource retirement and clean timing. Necessary retention can increase the live peak even while repairing correctness.

## First experiment: identify what pins the ring

Draw `allocation creator -> every alias reader -> owner scope close`. If the owner scope spans a whole layer loop, completed per-layer intermediates can remain resident. Move only eligible scratch into a sublayer/layer scope and retain all outputs/readers that outlive it.

For a manual-scope failure, keep the reproducing sequence and compare a narrow legal AUTO-scope repair. Inspect added creator retention separately from added TensorMap ordering; do not label a mixed graph repair as pure lifetime evidence.

**Expected signal:** the relevant allocations retire after their true last use and owner close, with repeated-call correctness. **Counterevidence:** the oldest still-live allocation pins the ring, deeper scopes fold into the same runtime ring, or the repair only hides a missing execution edge. See [dependency and live-set controls](../references/history-lessons.md#dependency-and-live-set-controls).

## Correctness and validation

Maintain the original failure sequence, long/ragged inputs and scratch turnover. A missing creator edge is a lead, not direct proof of overwrite. One passing request cannot validate lifetime. Keep heap-size changes out of the controlled scope experiment.

## Scope and related skills

This owns allocation lifetime. Task order is 016 and the accounting of independent runtime pools is 019. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S2 manual-scope-lifetime; S3 ring heap and scheduling guides; commit [22304906](https://github.com/hw-native-sys/pypto-lib/commit/22304906fc090dcfbffc7411cd52e00571bea90b) localizes GLM scratch and layer scopes. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
