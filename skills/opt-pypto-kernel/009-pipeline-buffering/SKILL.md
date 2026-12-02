---
name: 009-pipeline-buffering
description: Overlap PyPTO kernel transfers and computation with supported pipelines, explicit slot ownership, reuse events and bounded buffers.
---

# Overlap Transfers and Compute with Correct Buffering

## Use when

Load, Cube, Vector or FIXPIPE phases serialize despite independent work and enough on-chip storage.

## Procedure

1. Draw per-tile stages and resources: GM-to-L1, L1-to-L0, Cube, accumulator drain, Vector, final store. Identify which buffers each stage reads and overwrites.
2. Compare a plain range baseline with a small `pl.pipeline(..., stage=2)` candidate when supported. Verify actual buffer replication and overlap in generated code; the DSL annotation alone is not evidence.
3. For native pipelines, replace a broad barrier only after assigning each dependency to a precise producer-consumer or reuse event. Protect L1 from overwrite until L0 transfer completes, L0 until Cube consumes it, and Acc until its drain completes.
4. For cross-core C/V FIFOs, track push, pop and release per slot and per AIV lane. Retain both lane credits where required. One tile pushed twice is not automatically two independently owned payloads.
5. Include startup, empty streams, wraparound and tail drains. Drain outstanding reuse events before returning or reusing the event IDs.
6. Sweep a bounded slot/depth range with unchanged work. More depth can consume UB/L1 and reduce occupancy; separate this from a tile change.

## First experiment: include the first K step in the pipeline

Where the exact lowering supports it, compare a peeled first matmul with an initializing accumulate inside the whole loop:

```python
# Accumulator creation/type and supported op spelling depend on this kernel.
for kb in pl.pipeline(0, k_steps, stage=2):
    ...  # Load this K fragment inside the loop.
    acc = pl.matmul_acc(acc, a, b, init_cond=(kb == 0))
```

Compile the exact accumulator/launch form. Do not copy this into a form whose lowering requires an Acc-space destination but produces a GM tensor. A branch already folded by the compiler may have no cost to remove; the useful case is bringing an otherwise unpipelined first load into the loop.

For a FIFO trial, write a slot ledger: producer issues, consumer reads, release acknowledgment, next overwrite and final drain, for each AIV lane. Vary depth only after that ledger is correct.

**Expected signal:** the first transfer or a repeated all-pipe barrier stops serializing useful work. **Counterevidence:** slot aliasing, changed rounding, missing lane credit, a deadlock at wraparound, or no measured overlap. See [split-K initialization](../references/history-lessons.md#split-k-initialization-and-tile-resource-controls) and [pipeline events](../references/history-lessons.md#pipeline-and-reduction-events).

## Derive a retained-KV ring from consumer lag

For same-AIC QK/PV reuse, inventory the second GM load, retain QK's Mat tile, and let PV slice the matching slot. In a pipeline admitting one new tile per tick with PV delayed by two ticks, a three-slot ring permits the intended cadence:

```text
tick          0       1       2       3       4
QK writes     slot0   slot1   slot2   slot0   slot1
PV reads                      slot0   slot1   slot2
```

This `lag + 1` construction assumes the listed cadence and completion of each final reader before reuse. Prove release/overwrite events per slot, startup, partial tails and drain; do not rely on program order for asynchronous pipe completion. Fewer slots can require explicit backpressure, and more readers or a larger pre-launch distance can require more storage. Include the ring in the real per-configuration memory report.

A manually proposed load/PV overlap may still be serialized by one shared MTE2-to-MTE1 event. Verify the timeline. Removing a required event creates a race, not overlap; choose a legal resource-specific protocol or retain the baseline.

## Distinguish transport depth from local live pops

Where the installed API supports separate global ring and local consumer-FIFO depths, count all simultaneously live popped tiles and alias readers before reducing local storage. A deeper GM ring does not require every local consumer buffer to grow equally, but an undersized local FIFO can overwrite a still-live value. Verify target support and preserve initial credits, unused-slot drains and the final exit acknowledgement in the complete mixed caller. See [compiler controls](../references/compiler-controls.md).

## Correctness and validation

Run repeated calls with short, one-tile, odd-panel and long streams. Check both split-AIV branches and exact output/state. Confirm real overlap in a valid trace and remeasure without instrumentation. A prior regression with stage=2 is workload evidence, not a permanent prohibition.

## Scope and related skills

This is in-core overlap. Inter-task early staging belongs to 017; cache warming belongs to 013. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S1 pipeline and cross-core-slot cases; commit [873aad6f](https://github.com/hw-native-sys/pypto-lib/commit/873aad6fe650e4c6fdefd117361d770616479799) replaces per-panel full barriers with paired reuse events; [31ed39ac](https://github.com/hw-native-sys/pypto-lib/commit/31ed39ac175c453cdbfcc48bdade045797a27a64) changes projection pipeline depth. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
