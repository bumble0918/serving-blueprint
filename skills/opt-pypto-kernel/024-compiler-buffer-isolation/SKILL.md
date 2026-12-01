---
name: 024-compiler-buffer-isolation
description: Remove allocation-induced PyPTO kernel serialization using proved storage identities, supported planner controls and measured overlap.
---

# Isolate Compiler-Managed Buffers When Reuse Serializes Work

## Use when

A requested pipeline remains serialized, generated code inserts WAR/reuse waits between logically independent tiles, or a planner aliases storage that could otherwise serve overlapping operations.

## Procedure

1. Match fixed source, compile options, shape, dtype and target. Trace logical tile producers/views/readers through pass snapshots, memory identities and final events/addresses. Distinguish a true data hazard from an allocator-induced reuse hazard.
2. Identify the smallest pair of independent values whose live overlap could hide a measured stall. Estimate extra Mat/Acc/Vec including padding, compiler staging, FIFO and epilogue storage.
3. Where the installed frontend supports it, bind newly produced storage to distinct named allocations. Names describe allocation identity; views and inplace updates must preserve the source allocation. Do not assign a new independent name to an alias to pretend it is separate storage.
4. Recompile and inspect initialization, physical placement and final waits. Distinct logical names without distinct surviving allocation identities do not prove isolation. A pinned on-chip allocation is not host pinned memory and is not automatic double buffering.
5. If planner choice is an authorized compile knob, compare one supported planner while preserving the entire original configuration. Some planners reject explicit named/slot forms or delegate addresses to a later tool; do not treat a missing frontend address report as failure or switch planners to hide an invalid lifetime.
6. For dynamic slots, prove no incompatible live values share the same slot across iterations. Slot declaration alone does not reorder computation or establish asynchronous release.
7. Verify the intended overlap in valid traces and measure the original operator. More storage can reduce useful tile size, occupancy or other scope overlap.

## First experiment

On frontend versions supporting inline tile annotations, a pattern to probe is:

```python
left: pl.Tile[[32, 128], pl.FP32, pl.MemRef("left_private"), pl.Mem.Vec] = pl.load(
    x, [0, 0], [32, 128]
)
right: pl.Tile[[32, 128], pl.FP32, pl.MemRef("right_private"), pl.Mem.Vec] = pl.load(
    x, [32, 0], [32, 128]
)
```

This is a version-dependent compiler probe; retain the original useful computation and check actual syntax/backend support. It creates storage identities, not a timing guarantee. Compare one isolated pair against automatic reuse at fixed geometry.

**Expected signal:** final allocation/event evidence shows independence and the target pipe overlap or caller latency improves. **Counterevidence:** the same addresses/waits remain, a real alias requires the wait, allocation fails, or added footprint erases the gain.

## Correctness and validation

Cover tails, maximum extents, repeated slot wraparound, views/inplace updates, active AIV lanes and changed-input calls. Preserve RAW/WAR/WAW semantics and final consumers. Retain resource/codegen evidence for each affected backend/configuration; the scope's logical payload is not its full physical allocation.

## Scope and related skills

008 chooses fragment geometry, 009 protects temporal slot ownership and 018 protects runtime GM allocation lifetime. This skill changes compiler-managed physical storage identity/planning. Use [compiler controls](../references/compiler-controls.md) and [the parent](../SKILL.md).

## Evidence

The compiler/API and projection-pipeline material supplies named-allocation, planner and live-FIFO caveats. See [coverage](../references/coverage.md); these are conditional mechanisms to verify on the installed compiler, not universal supported signatures or speedups.
