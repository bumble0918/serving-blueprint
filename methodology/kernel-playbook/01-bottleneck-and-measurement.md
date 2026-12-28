# 01 — Bottleneck Analysis & Measurement Controls

Loop: **freeze contract → correct stable baseline → profile one question → single controlled mechanism → validate → clean target measurement → recompute bottleneck**.

## Timing Boundary Matrix

| Metric | Boundary / Meaning | Limit |
| --- | --- | --- |
| Synchronized host call | Common monotonic start before prepared call, end after confirmed completion | Includes submit/completion/wait — not pure host CPU |
| Device event interval | Interval between actual device events | Graph-replay events can retain **stale timestamps**; verify with injected delay |
| Device entry window | First relevant task boundary to final relevant completion in one invocation | Must state start/finish semantics and included dispatch gaps |
| Task-duration sum / per-core union | Intervals selected by attribution rule | Sums double-count overlap; unions still differ from entry span |
| Stage window / finish delta | Tagged envelope vs adjacent completion diff | Different quantities under overlap or early staging |
| Simulator / PMU / model estimate | Pipe activity, standalone cycles, or constrained schedule estimate | Explanatory evidence only — not production latency |

Never subtract independently measured medians to assign stage costs, or add a host span to the device interval it already covers. Distributed rank-max duration and global earliest-start/latest-end (requires common clock) are distinct; fastest-rank medians are diagnostics only.

## Critical Confounds & Noise Floor

- **Graph-replay event staleness**: Device events embedded in replayed graphs can retain stale timestamps or fail under timing/external-event flag combinations. Validate with an injected-delay experiment.
- **Refresh vs resident L2 confound**: H2D uploads **outside** the timer and output sentinel restores still alter L2 (evicting input cache lines). Match refresh policy or run resident/refresh/resident controls.
- **Counter granularity**: `hit / (hit + miss)` ≠ byte hit rate when hit/miss event byte granularities differ.
- **Repeat-baseline noise floor**: Observed ~**1.37%** repeat-baseline drift in `b1f5152b` (TP4 fastest-rank median changed ~**1.42%** — indistinguishable from drift). Interleave/bracket variants and repeat a matched baseline before attributing small gains.
- **Placement variance vs kernel bug**: A historical HCA investigation saw three level-4 makespans of 762.46, 882.94, and 866.86 µs from 34 identical binaries (8 dispatched CMP blocks waiting while 8 compatible MIX groups sat idle for 122.68 µs). Variance alone does not prove a runtime defect; correlate `ready enqueue → batch pop → slot choice → dispatch → start → completion` with compatible-core occupancy.
- **Independent-op ≠ full-graph speedup**: Locally faster operators can regress the caller through readiness delay, extra live storage, or core contention (e.g., HC-pre fusion `77e253ea` reverted by `f6edcc9e`).
- **Amdahl estimate**: `1 / (1 - f + f / s)` applies only to a matched, non-overlapping fraction `f`; contention and bottleneck movement invalidate multiplying independent ratios.
- **Revision conflict warning**: Source notes disagree on `for pl.spmd` dependency tracking; prefer the captured context manager `with pl.spmd(...) as done:`.
- **Optional comparison helper**: Root `scripts/compare_results.py --baseline before.json --candidate after.json` (stdlib-only; checks exact `comparison` object equality, rejects failed validation, duplicate IDs, nonfinite samples, and input overwrite; reports median ratios and p10/p90).

## Decision-Layer Routing

| Layer | Controlled Variable | Playbook |
| --- | --- | --- |
| Task schedule / host boundary | Submit counts, `pl.spmd`, `sync_start`, early staging, active rows | [02-task-granularity-and-scheduling.md](02-task-granularity-and-scheduling.md) |
| Reuse / fusion / residency | Shared preprocessing, fusion boundaries, L2 `BYPASS`/warm, GM residency | [03-reuse-fusion-and-residency.md](03-reuse-fusion-and-residency.md) |
| In-core math / tiles / layout | Cube mapping, M/N/K budget, reuse events, AIV lanes, NZ/packed strides | [04-matrix-tile-pipeline-and-layout.md](04-matrix-tile-pipeline-and-layout.md) |
| Streaming / TopK / state | Online softmax, split reductions, exact TopK, recurrent snapshots | [05-streaming-reduction-topk-and-state.md](05-streaming-reduction-topk-and-state.md) |
| Dependencies / capacity / comm | `AUTO` vs manual deps, scope lifetime, pool headroom, `defer_wait` | [06-dependencies-capacity-and-comm.md](06-dependencies-capacity-and-comm.md) |

Hardware/ABI constraints and `PH001` / `MemRef` / compiler proof rules live in [ascend-compiler-and-abi.md](../hardware-invariants/ascend-compiler-and-abi.md).
