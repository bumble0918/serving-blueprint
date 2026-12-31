---
name: methodology
description: Opt-in guided reference for Ascend, PyPTO, and Simpler runtime invariants, profiling recipes, kernel optimization playbooks, and serving patterns. Load selectively only when troubleshooting or optimizing; not a hard contract or default preload.
---

# Guided Methodology Reference

This directory is **opt-in guided reference context** — it is **not** a hard contract, **not** an automated gate, and **not** a default preload for frontier models. Verification gates live in `validation/` and `contracts/`; target repo mainline code and live validator outputs always take precedence over notes here.

Load only the specific file matching the active bottleneck or hardware/runtime question:

| Topic | File | Load When |
| --- | --- | --- |
| Runtime & async dispatch | [hardware-invariants/pypto-simpler-runtime.md](hardware-invariants/pypto-simpler-runtime.md) | Working with `DistributedWorker.submit`, forked L3 shared memory, 2-slot ownership, `StaticDeviceTensor`, or timeout/cancel handling |
| Compiler, ABI & numeric quirks | [hardware-invariants/ascend-compiler-and-abi.md](hardware-invariants/ascend-compiler-and-abi.md) | Hit compiler rejection, scope/ring-heap rules, cross-core FIFO credits, packed FP4/MXFP8/E8M0/argmax quirks, or raw ABI mismatches |
| Profiling & trace capture | [diagnostics/profiling-and-trace-guide.md](diagnostics/profiling-and-trace-guide.md) | Collecting Simpler STRACE device wall, chip swimlane, per-pass IR dumps, PMU counters, or merging Host traces |
| Symptom routing | [diagnostics/symptom-routing-tree.md](diagnostics/symptom-routing-tree.md) | Triaging TTFT, decode idle, short-output ITL tails, prefix mismatch, concurrency errors, state churn, or compile/runtime limits |
| Bottleneck & measurement | [kernel-playbook/01-bottleneck-and-measurement.md](kernel-playbook/01-bottleneck-and-measurement.md) | Comparing timing boundaries, graph-replay staleness, L2 refresh confounds, noise floor, or independent-op vs full-graph claims |
| Task granularity & scheduling | [kernel-playbook/02-task-granularity-and-scheduling.md](kernel-playbook/02-task-granularity-and-scheduling.md) | Tuning `pl.spmd`, `sync_start`, L2 submission composition, `allow_early_resolve`, or active-row pruning |
| Reuse, fusion & residency | [kernel-playbook/03-reuse-fusion-and-residency.md](kernel-playbook/03-reuse-fusion-and-residency.md) | Choosing between L2 `BYPASS`, SDMA `pl.prefetch`, GM resident inputs, shared preprocessing, or selective fusion |
| Matrix tiles, pipeline & layout | [kernel-playbook/04-matrix-tile-pipeline-and-layout.md](kernel-playbook/04-matrix-tile-pipeline-and-layout.md) | Tuning Cube M/N/K tiles, Mat/L0/Acc reuse events, AIV lane shards, or NZ/packed physical layouts |
| Streaming, TopK & state | [kernel-playbook/05-streaming-reduction-topk-and-state.md](kernel-playbook/05-streaming-reduction-topk-and-state.md) | Designing online softmax, split/merge reductions, exact TopK leaf merging, or recurrent/speculative state chains |
| Dependencies, capacity & comm | [kernel-playbook/06-dependencies-capacity-and-comm.md](kernel-playbook/06-dependencies-capacity-and-comm.md) | Editing `AUTO` vs explicit deps, ring-heap lifetime, capacity pools, or distributed `defer_wait` protocols |
| Serving patterns | [serving-patterns/pypto-serving-patterns.md](serving-patterns/pypto-serving-patterns.md) | Applying historical model-integration patterns or avoiding mixed-batch tail, TPOT, `stable-task-args`, and incremental-output traps |
| Validation & profile checklist | [serving-patterns/validation-and-profile-checklist.md](serving-patterns/validation-and-profile-checklist.md) | Checking the 7 core serving invariants, clean A/B vs diagnostic profiling separation, or evaluating opt-in feature A/B win/lose boundaries |

For cross-topology accuracy verification (L1/L2/L3 gates), see `validation/accuracy/layered-precision-verification.md` in the Serving Blueprint repository.
