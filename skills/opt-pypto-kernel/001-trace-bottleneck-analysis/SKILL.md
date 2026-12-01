---
name: 001-trace-bottleneck-analysis
description: Analyze PyPTO kernel critical paths, dispatch delays, placement variance and pipe stalls with the target runtime before selecting an optimization.
---

# Analyze Traces and Select the Bottleneck

## Use when

The hot stage or reason for a gap is unknown, a local improvement did not improve the requested caller, or matched repeated builds vary materially.

## Procedure

1. Resolve the target's real correctness/timing entry and installed compiler/runtime. Capture validated start/end records for task execution and add FIN/dispatch/core fields only when their attribution is needed. No repository-specific runner, script or capture-level spelling is assumed.
2. Match source/build, input/state, program, invocation, rank, epoch and dynamic route. Decode clock domains through the installed runtime's supported converter. Check raw/decoded counts, collector reconciliation, dropped/overflow status and every expected physical AIC/AIV row.
3. Reconstruct the duration-weighted dependency path as an unlimited-resource cross-check. For the Observed path include actual same-core predecessors and stalls; use an installed runtime analyzer when available and explicitly limit conclusions if the capture lacks necessary metadata.
4. Separate producer execution end, FIN observation, ordinary readiness, consumer dispatch and execution start. Negative ready-to-dispatch intervals can indicate early staging. Do not clip them and add the rest as a removable time budget.
5. Inspect compatible physical resource occupancy before naming a pickup blocker. Untimed allocator/control nodes still matter for reachability. Numeric task IDs are build-local; locate the actual generated submit/callee and inlined source occurrence.
6. For a busy task, collect PMU through the available runtime/profiler and inspect generated code. Counters identify hypotheses, not a unique cause. Confirm actual input/scale reuse, transfer counts, reductions and live Mat/Acc/Vec.
7. Use a generated single-core simulator case for instruction/event questions. Wire representative control values, dynamic bounds and indices, and verify useful work and both intended AIV branches. A successful empty export is invalid evidence.
8. For an authorized native diagnostic, label phase probes as issue or completion, audit raw ABI positions, isolate per-core/invocation storage and remove probes before final ordinary measurement.
9. If estimating an ideal schedule, retain off-path resource demand, physical MIX pairing, waves and all completion outputs. Report topology support, fixed-duration assumptions, lower/feasible bounds and solver status; it is not measured latency or a hardware optimum.

## First analysis and expected result

Use [the profiling playbook](../references/profiling-playbook.md) for artifact matching, dependency reduction, per-pass IR, counter calibration and stage windows. Produce one bottleneck table: exact occurrence, Observed-path contribution, preceding gap, contention/pipe evidence, source location and chosen skill.

A host bind/copy bottleneck routes to 023. Worker waves/submission overhead route to 002. Reused physical addresses introducing WAR waits route to 024. A long recurrence can route to 025 after checking its state algebra. Source changes disappearing during lowering require per-pass diagnosis before another parameter sweep.

For repeated-build instability first control state, cache, device conditions, launch/config identity and instrumentation. Already-dispatched blocks waiting while compatible groups are idle justify a placement hypothesis, not a proved runtime defect or an automatic operator workaround. See [placement evidence](../references/optimization-methodology.md#identify-runtime-placement-with-the-right-evidence).

## Correctness and validation

The full invocation span is `max(end)-min(start)` across all participating blocks/lanes; do not sum their durations or divide full GEMM FLOPs by one selected worker. Physical rows, graph topology and timing passes must match. A simulator does not reproduce the full multi-core workload; an instrumented interval is not the clean formal metric.

## Scope and related skills

Diagnosis stays here; numbered transformation skills are selected through [index.md](../index.md). Use [the parent measurement workflow](../SKILL.md) to decide whether the trial helped. No external repository script is required.

## Evidence

The collection absorbs critical-path, utilization, in-core, finite-resource scheduling and capture-integrity methods. [Historical lessons](../references/history-lessons.md) and [public provenance](../references/sources.md) preserve their evidence boundaries.
