---
name: opt-pypto-kernel
description: Optimize PyPTO operators in any project using a fixed correctness and timing contract, bottleneck-driven profiling, generated-code evidence and deduplicated mechanism skills.
---

# Optimize PyPTO Operators

Use this collection for a standalone PyPTO operator or a task-authorized composition. The baseline can be an existing PyPTO kernel, a native implementation or another framework. The deliverable follows the task's implementation restrictions: a native diagnostic control does not authorize a native production fast path when pure PyPTO is required.

The collection supplies methods rather than a repository runner. Resolve the target's real entry, reference, comparator, timing adapter, compiler and runtime. No model checkout, benchmark environment variable, external skill installation or particular directory structure is required. The only top-level entry is this `SKILL.md`; each numbered child has its own `SKILL.md`.

Numbered entries cover kernel transformations plus the profiling and resource diagnosis needed to choose them. Host transfer and distributed-protocol methods apply only to those boundaries already included in the requested operator. Public source links are optional evidence; code snippets illustrate version-dependent PyPTO APIs. The optional comparison helper lives at the repository root `scripts/compare_results.py` and has no repository or framework dependency.

The loop is **freeze the contract -> establish a correct stable baseline -> profile one question -> select a mechanism -> implement a controlled trial -> validate -> measure the original target -> update the bottleneck**. Use [index.md](index.md) to choose skills and [the methodology](references/optimization-methodology.md) for algorithm/schedule/execution decisions.

## 1. Resolve the actual operator and contract

Record the callable and invocation, all requested cases, logical and physical shapes, active rows/request offsets, dtypes, scales, layouts/strides, outputs, mutable state, masks, hardware/topology and allowed source changes. Do not infer actual work from padded capacity, model names or a historical example.

Keep the original input construction, independent reference, comparator and numerical thresholds. If the existing baseline fails its reference, preserve the failure and localize the first divergence before using it as a performance control. Equivalence to a failing baseline does not establish independent correctness. Reference repairs require a separately justified common baseline; never weaken acceptance to promote a candidate.

State the timing metric, start/end boundaries, units, warmup/rounds, statistic, state reset/advance policy and preparation/readback rules. Preserve a task-specified profiler-based metric even when another timer is convenient. Diagnostic spans or summed task durations must not silently replace it. Read [measurement.md](references/measurement.md) before a cross-framework or stateful comparison.

Use the actual installed PyPTO/compiler/runtime identities and target capabilities. Check import origin and API signatures instead of inferring them from an environment label. Keep compilation, device execution and profiling permissions distinct; an environment failure is not a kernel capability result.

## 2. Establish a correct and stable baseline

Run the real correctness entry and confirm that required outputs and state were checked. Freeze or replay input/reference data through the project's supported interface. Test the changed semantics, not an unrelated full-model gate. Preserve supplied case coverage and workload; do not replace it with an easier diagnostic shape.

Benchmark using the target's existing callable/timer or a minimal adapter that preserves its contract. For a new adapter, explicitly synchronize asynchronous work at the agreed boundary, prepare inputs outside or inside that boundary as specified, and retain per-round samples. Repeated timed rounds within one prepared process usually reduce setup variance; use task-defined sample counts rather than a collection-wide mandatory default.

Keep performance timing separate from diagnostic profiling unless the formal metric explicitly includes a particular capture protocol. Record whether host submission, H2D, output readback and synchronization are included. A correct result without samples is not a timing result. A failing direct invocation must return failure to its caller after saving evidence.

Compare baseline and candidate on the same allocated devices with matched public work and a fixed per-implementation environment. For cross-framework comparisons, record each implementation's distinct toolchain and numerical contract honestly. Interleave/bracket variants and preserve repeat-baseline drift, both distributions and unsuccessful runs.

Repeat a matched baseline before attributing a small gain. Variation triggers state/build/cache/device/instrumentation controls, then [placement diagnosis](references/optimization-methodology.md#stabilize-the-comparison-before-attributing-a-cause) when supported. It is not proof of a scheduler defect. A local speedup inside the observed noise remains inconclusive.

Use the task's primary statistic and also retain mean/median/spread where useful. Aligned distributed samples can report each round's maximum rank duration; a global earliest-start/latest-end envelope requires a common clock. Fastest-rank statistics are separately labeled diagnostics, not replacements for a synchronized step metric. Never subtract independent medians to assign stage costs.

The shared [comparison helper](../../scripts/compare_results.py) accepts portable JSON records and rejects mismatched experiment contexts, incomplete case sets and failed validation. It reports median ratios; use it as a descriptive supplement when the formal metric uses a different statistic. Its [schema](references/measurement.md#portable-comparison-records) is independent of the target's runner.

## 3. Profile from the task schedule to the hot kernel

Use [001](001-trace-bottleneck-analysis/SKILL.md) and the [profiling playbook](references/profiling-playbook.md). Discover supported collection through the target entry or installed runtime, preserving original configuration. Choose the least intrusive evidence that answers the question:

| Question | Evidence to collect |
| --- | --- |
| Is overhead outside device execution dominant? | Host submit/bind/copy spans alongside the declared device timer |
| Which tasks and tails occupy the schedule? | Validated task start/end records, graph and names |
| Why does a consumer start late? | Producer end/FIN, consumer dispatch/start and compatible core occupancy |
| Which pipe or resource is expensive? | PMU, generated instructions, live-memory reports and a load/store ledger |
| Which operation or event serializes one kernel? | A representative generated single-core simulator case or narrow native probes |
| Which allocation cannot retire? | Runtime resource counters, scope/creator identities and the oldest live consumers |

On Simpler, use [STRACE device wall](references/profiling-playbook.md#collect-simpler-strace-device-wall) for routine callable timing and [chip swimlane capture](references/profiling-playbook.md#collect-a-chip-swimlane) when the diagnosis needs AIC/AIV task timing or scheduler and orchestrator phases. Both procedures include the collection settings, output files and offline commands.

A task-execution capture may need only low-overhead start/end records; dispatch/early-staging questions require the corresponding higher-detail fields. Capture-level numbers and CLI spellings are runtime adapters, not universal requirements. Use matching program, invocation, rank, epoch, source/build and dynamic branch identity across graph and timing passes. Do not select artifacts by global modification time or overwrite repeated captures.

Normalize timestamp units through the runtime's supported clock decoder. Verify record counts, all active AIC/AIV lanes, dropped/overflow status and collector reconciliation. A missing field is unknown, not zero. A simulator must execute representative loop counts, indices, controls and both intended AIV branches; a near-empty trace is not a fast kernel.

Inspect the Observed critical path and resource contention. Static dependency CPM assumes unlimited resources; task-duration sums double-count overlap. Distinguish producer end-to-FIN, ready-to-dispatch and dispatch-to-start. Already-dispatched work waiting on a core has a different cause from an unready task.

If a known stage needs repeated in-context timing, use runtime-supported tagged stage windows or a narrow diagnostic adapter. Confirm the actual dispatch/finish boundary and occurrence guard; a finish-boundary delta is not a stage duration. Remove instrumentation for final ordinary timing. Diagnostic collection can change early staging and scheduler behavior.

Produce one bottleneck record: exact task/source occurrence, critical contribution, preceding stall/contending resource, work/bytes or pipe evidence, selected skill and a falsifiable predicted effect.

## 4. Select one mechanism and a useful experiment

Use [the index](index.md), not every skill as a checklist. Unneeded work, duplicated transforms and permitted mathematical changes belong to algorithm/work; boundaries/readiness/worker geometry to scheduling; operand transfers and storage/fragment choices to in-core execution. A noncritical task can still matter by contending for critical resources.

Count actual useful/logical elements, passes and trip counts. Check generated arithmetic/transfers before a device sweep: a source rewrite already lowered identically offers no demonstrated kernel-work saving. Also inspect orchestration, descriptors, launch options and compiler configuration before calling the entire program unchanged.

State expected saved work/bytes/submissions/stall and added live storage, synchronization or numerical risk. Change one independent variable first; compound candidates need ablation or an explicit attribution limit. Start with structural opportunities at the evidenced bottleneck, then bounded parameter sweeps. Use [compiler controls](references/compiler-controls.md) only when their effects address that evidence.

Accumulate compatible winners into the best correct implementation and remeasure the combination; historical percentages are not additive. Prioritize by exposed path contribution and occurrence/shape distribution. Use the conditional Amdahl estimate in [measurement.md](references/measurement.md#prioritize-experiments-without-changing-the-workload), not summed overlapping busy times or a proxy model for latency quantiles.

At a plateau, compare a supported faster reference and isolate remaining algorithm/layout/primitive/lowering/runtime differences. One failed compile, device queue, neutral parameter sweep or exhausted budget does not establish a platform limit. Retain untried hypotheses and distinguish an evidenced plateau from incomplete exploration.

## 5. Validate at the original boundary

1. Compile the actual target expression with the actual planner. Inspect intermediate/final code, physical allocation, copies, events and launch geometry. Some planners do not emit the same address-allocation report; use equivalent evidence rather than requiring an unavailable filename.
2. Run the original gates for every affected case. Add narrow changed-behavior probes: zero/one/max active extents, tails, nonzero offsets, scale/packing groups, ties/special values and repeated changed-input calls as appropriate. Do not add unrelated full-model acceptance requirements to a standalone kernel task.
3. Check semantic ordering, allocator retention, FIFO credits, final acknowledgements, public output coverage and state freshness independently. For recurrence or prefill/decode continuation use [025](025-recurrent-state-decomposition/SKILL.md). Exact isolated arithmetic does not qualify the full mixed-task lifecycle.
4. Compare clean formal measurements with matching controls. Include supported-shape regressions, preparation/memory cost and uncertainty. If a formal verifier is supplied, local probes/simulator results supplement rather than replace it.
5. Reprofile only when a significant change, unexplained result or moving bottleneck justifies it. Avoid rerunning every diagnostic for each reversible trial.

Retain the simplest supported candidate among indistinguishable results. Label stage-only, capacity-only, compile-only, incorrect, noisy and unmeasured outcomes. Keep the best verified result when work ends and explain what remains unresolved.

## 6. Deliver a reviewable result

Return source diff, exact input/build/timing identities, validation commands/results, baseline/candidate samples and statistic, bottleneck/mechanism evidence, added resources, regressions and limits. Artifacts belong in the task's chosen writable directory; this collection prescribes no host-specific location or project-specific cache layout.

Extend a matching mechanism when retaining knowledge; add a numbered skill only for a distinct trigger/transformation/proof obligation. Preserve version-bound failures and recheck conditions without turning them into permanent prohibitions. Do not import source workflows for external issue publication, shared installation updates, search orchestration or model deployment.

[coverage.md](references/coverage.md) records the source-topic audit and explicit exclusions. [sources.md](references/sources.md) contains optional public historical provenance; no procedure requires the referenced repository. All instructions remain usable when this directory is copied into another project; the optional comparison helper lives in the repository root `scripts/compare_results.py`.
