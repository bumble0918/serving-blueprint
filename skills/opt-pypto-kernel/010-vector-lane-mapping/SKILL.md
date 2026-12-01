---
name: 010-vector-lane-mapping
description: Distribute PyPTO kernel Vector work across physical AIV lanes with correct shard, scale, output and protocol ownership.
---

# Map Vector Work to Physical AIV Lanes

## Use when

Cube is fed by serial Vector preparation, one MIX AIV lane is idle, or narrow row loops underuse vector instructions.

## Procedure

1. Inspect physical AIV rows and generated branches, not only logical block count. Identify whether the kernel uses one lane, both lanes cooperatively, or independent shards.
2. Partition independent rows, query halves or key fragments using the target-supported split-AIV construct. Resolve the actual installed DSL/API; do not assume another version's lane index convention.
3. Give each lane disjoint stores, private scratch and correct local/global extents. Keep packed scale groups intact or explicitly map ownership.
4. Batch row-wise operations into contiguous register/vector fragments where that reduces repeated loads and scalar setup. Keep small-buffer and bulk-store paths separate when measured.
5. Preserve shared Cube payload and FIFO ownership. A lane that has no arithmetic may still owe a protocol credit; do not predicate it away without proving the protocol.
6. Inspect each lane's instruction trace for distinct intended work. Nonzero VECTOR cycles on both lanes can come from duplicated setup and do not prove useful coverage.

## First experiment: give each lane explicit ownership

Write the global interval owned by `(logical block, AIV lane)` before changing code. For a two-lane shard of width C, lane-local column j may correspond to `lane * (C/2) + j`; odd/nondivisible widths require an explicit remainder strategy. Match scale groups, output offsets and valid extents to that interval rather than using a global extent with a local buffer.

Compare the existing route with a single explicit shard change. Inspect generated branches and per-lane traces. In a MIX task, compare the slower of the cooperating lanes and the full task span; do not add their durations.

**Expected signal:** independent useful work is distributed and the slow lane shortens. **Counterevidence:** duplicate full-width work on both lanes, overlapping stores, unused credits or tail corruption. See [physical layout, strides and lane ownership](../references/history-lessons.md#physical-layout-strides-and-lane-ownership).

## Verify explicit region and bridge semantics

In a manual no-split two-AIV region the body runs on each lane; allocate work using its lane ID. Keep Cube and collective barriers in valid owning regions. Explicit shard/gather bridges must use consistent split modes, and a no-split gather cannot generally combine different lane values. A bridge does not replace GM publication visibility. Validate both real physical lanes and the next consumer, including partial rows; see [compiler controls](../references/compiler-controls.md).

## Correctness and validation

Test odd row counts, partial lane assignments, worker reuse, nonzero offsets and repeated output tiles. Check public inactive zeros. Compare full invocation span and caller latency; twice as many active lanes need not halve time.

## Scope and related skills

This owns physical lane placement and vector fragments; use 002 for task pools and 006 for reduction algebra. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S1 matrix/lane cases and simulator lane caveats; S2 incore-profiling; commits [a1c2648f](https://github.com/hw-native-sys/pypto-lib/commit/a1c2648f592a291304d6e202d48f3cfaedbab11f), [ea95a4aa](https://github.com/hw-native-sys/pypto-lib/commit/ea95a4aa6e11a976755e85f7ec7cc982e6e3a6c7) and [54c15593](https://github.com/hw-native-sys/pypto-lib/commit/54c155933616276495f50104ff72fb79c224d45d). See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
