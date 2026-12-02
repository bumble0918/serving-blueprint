---
name: 008-cube-tile-budget
description: Tune PyPTO kernel M/N/K fragments against useful occupancy, transfer granularity and actual compiler live-memory allocation.
---

# Tune Cube Tiles Against Live Memory

## Use when

A critical matmul underuses Cube throughput, restreams weights, or hits Mat/Acc/Vec limits.

## Procedure

1. Record full and per-call M/N/K, operand layouts/dtypes, live weights, accumulators, row occupancy and pipeline depth. Give unrelated stages separate knobs.
2. Estimate `Acc=M*N*acc_bytes*live_accumulators` and buffered operand storage from M*K and N*K. Include softmax/epilogue scratch, padding and pipeline copies.
3. Locate the selected planner's actual allocation/live-memory output for every compiled candidate; no particular report filename or directory is required. Mat/L1 and Vec/UB are direct constraints. Left/Right are compiler-managed L0 staging, not independent DSL budgets.
4. Treat Acc capacity according to the exact op form: plain matmul may be compiler-subtiled with extra drains, while matmul_acc or on-chip consumers may be stricter. Compile the exact expression rather than assuming a fallback.
5. First explore row occupancy and weight reuse, then N and K separately. Trade K down to buy N only if useful contiguous transfer size remains sufficient on the target. GM granularity, recommended trailing width, NZ fractals and L2 cache lines are different constraints.
6. Inspect generated code for extra FIXPIPE drains or operand restreaming. A high Left/Right percentage alone is not a reason to shrink the DSL tile.
7. Combine compatible winners and probe neighbors; retain the baseline and previous winner. End this sweep when a round fails to improve beyond observed noise and no new resource or codegen evidence justifies another direction; this alone does not prove a platform-wide plateau.

## First experiment: a constrained tile funnel

Inspect the compiler's available performance hints alongside allocation/codegen evidence. PH001 is a performance hint, not an illegal-access verdict. Build a candidate table with `M/N/K`, load fragment versus compute fragment, live Mat/Acc/Vec, worker waves, validation and clean latency.

Change only M, N or K first. For example, a wider N reduces repeated activation quantization only when that quantization is inside the N loop; a retained full activation tile may remove rereads without widening the compute fragment. If N growth exceeds Mat, trade K down and recheck useful contiguous bytes. Keep Cube compute fragments separate from a larger buffered load panel when supported.

**Expected signal:** fewer operand restreams or better useful occupancy without excessive drains. **Counterevidence:** Acc subtiles/FIXPIPE drains, reduced worker parallelism, extra padding or Vec growth erase the gain. A favorable simulator result is a kernel candidate, not a full-prefill speedup.

See [split-K initialization and tile/resource controls](../references/history-lessons.md#split-k-initialization-and-tile-resource-controls).

## Attribute widening to the work it actually removes

Record row/candidate occupancy and actual K-loop trip counts before sweeping. A wider transfer fragment, a wider compute tile and multiple token tiles sharing one operand are different experiments. Compare generated code to distinguish fewer repeated operations/loads from a compiler-equivalent source rewrite, then include changed waves and buffer lifetime in the explanation.

Use the actual Mat/Acc/Vec allocation and target op legality. Historical fixed budgets and the distinction between a hard allocation failure and supported compiler sub-tiling cannot be transferred unchanged across backends or accumulator forms.

## Correctness and validation

Use the actual SKU/backend memory capacities; never add two AIV UB budgets or combine L1 and UB. Revalidate every tile and production occupancy. PV accumulators can exceed capacity even when QK fits. Analytic estimates rank hypotheses; actual compilation and target-device measurements decide.

## Scope and related skills

This owns fragment geometry and capacity. For allocation-induced reuse waits, route to 024 rather than shrinking every tile. Read compiler controls for planner-dependent report availability. Kernel scheduling is 002; buffer reuse synchronization is 009. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S2 cube-tile-tuning; S3 Cube tile guide; S1 M05 and A2/A3 capacity examples; commits [31ed39ac](https://github.com/hw-native-sys/pypto-lib/commit/31ed39ac175c453cdbfcc48bdade045797a27a64) and [8bbc8f5c](https://github.com/hw-native-sys/pypto-lib/commit/8bbc8f5ca6ac3fd72f9004f509099083d5be10c3). See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
