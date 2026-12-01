---
name: 025-recurrent-state-decomposition
description: Optimize stateful PyPTO kernels by separating ordered state propagation from independent preparation or outputs with correctly owned snapshots.
---

# Separate the State Chain from Independent Work

## Use when

A recurrent scan, gated update or speculative sampling chain serializes independent preparation/output work, or chunk size changes state-boundary cost significantly.

## Procedure

1. Write the true state transition `state[i+1] = F(state[i], input[i])` and output formula. Identify whether each output consumes pre-update state, post-update state or another snapshot. Do not parallelize the recurrence by source independence alone.
2. Separate input-local gates/projections/statistics from the ordered chain where dependencies permit. For chunked algorithms, derive the equivalent chunk transition and arithmetic/rounding boundaries before changing the chunk size.
3. Publish the exact state version each independent output needs and let output tasks consume those snapshots while the state chain advances. Alternatively retain a bounded recurrence inside one task to remove handoffs. These are separate experiments with different lifetime/parallelism costs.
4. Budget chunk-local Gram/solve work, snapshot tensors, live output buffers and tail handling. Fewer state boundaries do not imply proportional acceleration; larger chunks can add quadratic/cubic work or numerical instability.
5. Prove state/owner layout across prefill, decode and restore. A `[K,V]` to `[V,K]` mismatch can hide behind equal dimensions. Test asymmetric state values and the next real consumer, not only the immediate tensor shape.
6. Preserve convolution halo, positions, page/cache ownership, inactive slots, owner reordering and slot reuse. Padded steps must implement the state identity; zero input alone may still decay/mutate state.
7. For speculation preserve token snapshots, accepted-prefix commit and rejected-suffix rollback. A non-speculative core does not qualify a speculative caller.
8. Measure the complete requested operator using its reset/advance policy. Validate sequential continuation and final state independently before comparing timing.

## First experiment

Keep F unchanged and move only an input-local stage out of the serial loop, or split an output that uses a safely retained `state[i]` snapshot from the update chain. Observe whether the generated graph permits the intended overlap without retaining every state until the entire call ends.

For a chunk-algorithm trial, compare a small valid case to an independent sequential reference, including correlated/repeated keys, long gate ranges, partial chunks and multiple continuation calls. A change from chunk 16 to 128 reduces boundary count by eight but can increase solve/snapshot cost; it is not a tile-only speedup claim.

**Expected signal:** the true state-critical chain shortens or independent output work overlaps under the same numerical/state contract. **Counterevidence:** incorrect snapshot version, state-layout transpose, padding mutation, unstable solve or snapshot traffic that outweighs scheduling savings.

## Correctness and validation

Use nonzero independent references, deterministic adversarial states, changed inputs and a next decode/restore consumer. Check exact discrete IDs/acceptance decisions where required, floating outputs under original gates, touched and untouched state, mixed owner lengths, halo, rollback and repeated resource retirement. Baseline equivalence alone cannot qualify a failing independent oracle.

## Scope and related skills

005 owns streaming sufficient statistics; 002 changes launch granularity without deriving a new recurrence; 016/018 protect ordering and lifetime. This skill changes the decomposition of the state-dependent algorithm and its snapshots. See [stateful cases](../references/portable-cases.md#stateful-scans-and-speculative-recurrence) and [the parent workflow](../SKILL.md).

## Evidence

The absorbed recurrent/drafter and chunked state-space material distinguishes a merged core from a complete integration, FP16/BF16 state boundaries, transposed state ABIs, halo and speculation. Historical chunk counts and device measurements are not portable defaults.
