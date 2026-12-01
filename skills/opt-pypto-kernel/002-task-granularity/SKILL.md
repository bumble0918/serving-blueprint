---
name: 002-task-granularity
description: Tune PyPTO kernel task and invocation granularity, worker pools and consumer readiness when submission overhead or imbalance limits the requested metric.
---

# Balance Tasks and Worker Granularity

## Use when

Repeated host program submissions or AICPU dispatch dominate, a long worker tail leaves peers idle, or one stage has too little parallelism.

## Procedure

1. Count orchestration submissions, logical SPMD blocks and physical worker rows separately. `pl.spmd(N)` is one scheduling group with N logical blocks; it is not N independent producer completions.
2. For tiny independent tasks, move multiple work items into an inner `pl.range` within one core region or a bounded worker pool. For a large critical task, expose independent rows, heads, pages or sparse blocks as separate workers.
3. Size a pool by useful work and compatible AIC/AIV capacity. Assign `item = worker, worker + workers, ...` using the actual worker count (or prove a fixed-ceiling stride covers the full range). Balance ragged work by estimated rows/pages rather than request count alone.
4. Use `pl.parallel` for independent multi-stage chains; use SPMD for one replicated body. A single large SPMD producer may delay every downstream chunk until all producer blocks finish. Split at consumer slice/cohort boundaries when earlier readiness offsets extra scheduling overhead.
5. Give gather, score, attention, merge and quantization independent granularity knobs. Coarsen noncritical work only within its slack; avoid core monopolization that delays the critical branch.
6. Sweep a few reasoned worker/chunk choices, then inspect tail duration, wave count, submissions and caller latency. Recompute the critical path after a winner.

## First experiment: a bounded pool with complete coverage

The following is a launch-shape template; keep the original item body and dtype/layout code:

```python
workers = pl.max(1, pl.min(item_count, worker_cap))
with pl.spmd(workers, name_hint="bounded_stage") as done:
    worker = pl.tile.get_block_idx()
    for item in pl.range(worker, item_count, workers):
        ...  # Same independent useful item as the baseline.
```

Skip the launch or preserve the no-work completion protocol according to the caller's empty-work contract. For divisible and ragged counts, prove the mapping covers each item exactly once. Compare baseline, one smaller pool and one neighboring pool with unchanged arithmetic.

**Expected signal:** fewer physical dispatch/completion events or a shorter longest worker tail; a lower clean caller latency confirms benefit. **Counterevidence:** extra waves, lost consumer readiness or a longer tail. For cooperating cohorts, `sync_start=True` is a separate admission experiment: bound the group by compatible cluster capacity and stride by the launched width. It can reduce mean/tail while worsening median; do not add it to every SPMD launch.

See [bounded scheduling and synchronized starts](../references/history-lessons.md#bounded-scheduling-and-synchronized-starts).

## Tune host program boundaries separately from device tasks

If repeated per-rank program submissions dominate host time, compare composing compatible inline implementations into one callable. Preserve standalone JIT wrappers, public inputs/outputs, intermediate ownership, dynamic-shape bindings and completion before exposing results. Count host program submissions separately from logical task groups and physical blocks. A lower host submit/bind time can coexist with unchanged steady-state device latency; report the affected boundary.

For device grouping, retain one weight panel across several token tiles only when all tiles share that operand and have disjoint outputs. Grouping a per-batch loop can require homogeneous positions/lengths; otherwise use per-row metadata/scatter rather than silently borrowing one request's start position. Sweep neighbors: fewer blocks can save startup but also remove needed push/communication parallelism.

The methodology's host-composition case maps here; it is distinct from 023, which changes input-allocation/H2D lifetime.

## Correctness and validation

Prove exact item coverage, unique output ownership, non-divisible tails and empty-work behavior. Keep recurrences ordered inside each task. Preserve every cohort completion and join all public output writers. Validate small and large shapes; fewer blocks can either improve dispatch or underfill the chip.

## Scope and related skills

This changes submission/task granularity while preserving existing useful work. Use 022 to eliminate inactive work and 009 for overlap inside a kernel. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S1 M04 and A2/A3 granularity cases; commits [a18654d2](https://github.com/hw-native-sys/pypto-lib/commit/a18654d21c128d43d9823cbd26363481408eef1c), [79be1fd0](https://github.com/hw-native-sys/pypto-lib/commit/79be1fd05d545ac366d758750d2be3650848cf5f), [f1367920](https://github.com/hw-native-sys/pypto-lib/commit/f1367920c644bea1b1999b2444ed4535417ed8aa), [b7c33c2f](https://github.com/hw-native-sys/pypto-lib/commit/b7c33c2f2afe486e102758d2bd8cfd260fb8cdcf). See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
