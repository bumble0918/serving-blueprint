---
name: 007-selective-fusion
description: Fuse or split PyPTO kernel stage boundaries when saved transfers and handoffs exceed live-memory, readiness and parallelism costs.
---

# Fuse Useful Producer and Consumer Boundaries

## Use when

Adjacent stages exchange a large intermediate, duplicate loads, or pay repeated Cube-to-Vector task handoffs.

## Procedure

1. Enumerate all consumers and the union of the proposed fused task's predecessors. Estimate removed stores/loads and launches against added live storage, synchronization and delayed readiness.
2. Start with one boundary: cast/store epilogue, RoPE plus permutation, normalization plus final store, or adjacent `pl.at` regions. Keep unrelated branches independent.
3. For Cube plus Vector work, compare a MIX region that keeps the result on chip with separate stages. Budget both AIV lanes, cross-core payloads and FIFO slots using 008/009.
4. Preserve public intermediate outputs when other consumers need them. Retain original narrowing/rounding even when the GM round trip disappears.
5. Compare shared preprocessing with fusing the same preprocessing into every consumer. Packed low-bit consumer decoding helps only when saved materialization exceeds repeated decode across M tiles.
6. Inspect the new predecessor set and early-staging eligibility. A fusion that waits for a late query input can expose previously hidden gather work.
7. Split an oversized fusion back into independently tiled stages when live storage, lost parallelism or compiler lowering erases the gain.

## First experiment: one epilogue boundary

Keep a validated producer and fuse only its final cast/dequantization plus a lightweight consumer. Enumerate the original intermediate's other readers and the consumer's extra predecessors before editing. Budget the added residual/scales and preserve the original cast even when no GM store remains.

Compare three quantities: removed logical store/read bytes, fused task span, and original public caller latency. Recheck graph readiness: replacing two tasks with one can force an early producer to wait for an input used only by the epilogue. Compare a minimal fusion before attempting a whole attention/HC region.

**Expected signal:** one handoff/intermediate disappears and the critical path improves. **Counterevidence:** fewer tasks but a later start, poorer parallelism, longer FIFO retention or larger Vec peak. See [fusion wins and integrated reverts](../references/history-lessons.md#fusion-wins-and-integrated-reverts).

## Fuse a producer-side reduction only on identical values

An amax or statistic can sometimes be emitted from a tile the producer already loaded, eliminating a second scan. Match the removed pass's exact logical extent, dtype/narrowing, special-value policy and scale ownership; reducing wider pre-cast values is not equivalent to reducing rounded BF16 values. Include other consumers and the added reduction's live storage/readiness in the fusion decision.

When publishing directly into a collective, keep the visibility and epoch protocol in 020. A shorter handoff or an old-base fused win does not establish a new-base full-caller improvement.

## Correctness and validation

Validate exact boundary bytes where required, output publication, masks, aliases and last-reader ownership. A FIFO slot may be freed only after its final reader, or after an independent copy. Require a full-caller benchmark; a faster fused leaf can still slow the entry.

## Scope and related skills

Fusion changes a stage boundary. Shared computation remains 003, numeric substitutions 015, and the pipeline protocol 009. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S1 M09 and its positive/negative controls; commits [5354fd6f](https://github.com/hw-native-sys/pypto-lib/commit/5354fd6f0bc717932ae59a626dabe4071d203cda) and [a18654d2](https://github.com/hw-native-sys/pypto-lib/commit/a18654d21c128d43d9823cbd26363481408eef1c). HC fusion [77e253ea](https://github.com/hw-native-sys/pypto-lib/commit/77e253ea1e8aa14d58d9d29118a8cf205687f9ac) was reverted by [f6edcc9e](https://github.com/hw-native-sys/pypto-lib/commit/f6edcc9e3ee38de7115f90c27b6d9a1ba1c1df54): inspect both before reusing it. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
