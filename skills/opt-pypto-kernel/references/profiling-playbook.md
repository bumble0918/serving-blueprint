# Profiling Playbook: Evidence to an Optimization

Use [001](../001-trace-bottleneck-analysis/SKILL.md) after a valid baseline. Resolve the target's existing collection interface and the installed PyPTO/compiler/runtime tooling; this playbook assumes no repository runner or external skill script. Store captures in the task's writable artifact directory and identify them by the invocation that produced them.

## Choose the least intrusive evidence

| Question | Evidence | Limit |
| --- | --- | --- |
| Why do identical prepared calls vary? | Matched inputs/state, cache/device conditions, then dispatch/start and compatible-resource records | Variance alone proves no scheduler cause |
| Is host submission, binding or H2D dominant? | Host spans alongside the declared device timer | A host span can already include device waits |
| What occupies the device schedule? | Task start/end, dependency graph, names and active lanes | No FIN/dispatch causality without those fields |
| Why does a consumer start late? | Producer end/FIN, consumer dispatch/start and core occupancy | High-detail collection can perturb the schedule |
| What does a known stage cost in context? | Tagged stage windows or a narrow in-context adapter | Finish deltas differ from stage duration |
| What is expensive within a task? | PMU, generated instructions, live-memory reports and actual load/store counts | Busy counters overlap and need target-specific interpretation |
| What blocks one pipe? | A representative single-core simulator case or narrow native phase probes | Synthetic control inputs can skip the useful workload |
| What prevents allocation retirement? | Scope/resource counters plus creator/reader identities | Boundary samples are not exact instantaneous peaks |
| Where did a source change disappear? | Per-pass IR and final code/orchestration/config diff | Compile differences alone prove no performance benefit |

Capture execution records first and increase detail only for the current question. If the formal metric itself is a profiler protocol, preserve it and collect any additional diagnostics separately. Never install a new SDK or change a shared toolchain merely to match a historical example.

## Bind artifacts to the code that ran

Retain source/build/toolchain identity, normal invocation, workload/input/state identity, program, rank-to-device mapping when known, invocation, epoch and capture mode. Locate artifacts through the run's actual returned/logged output location; no particular directory or file spelling is required.

Map a hot occurrence through:

```text
invocation/program/rank/epoch
  -> logical task and active physical block/lane records
  -> callable/name mapping and generated submit site
  -> source region or callee, including its inlined occurrence
  -> generated IR/native kernel and relevant allocation/events
```

Do not match two builds by numeric task ID. Include untimed allocation/control nodes in graph reachability. Check raw/decoded counts, expected blocks times active kernel lanes, collector reconciliation and dropped/overflow status. A successful exit with no reconcile record does not prove completeness. Missing rank/task/lane data is unknown, never zero.

Use the selected runtime's supported clock conversion. Do not join independent raw AICPU/AICore cycle fields manually. Preserve per-physical-row semantics when a task has AIC plus multiple AIV participants. Capture more than the first cold invocation when interpreting steady-state performance, and retain unique output paths/hashes so repeated captures cannot overwrite one another.

When graph collection and timing are separate physical passes, match topology and starting state. Device-controlled predicates can choose a different branch; communication/state epochs may advance on both passes. A failed stateful call can have partially mutated caches; restore a valid state before a new diagnostic, rather than replaying it unchanged.

## Reconstruct the path and classify gaps

Use a runtime-supported critical-path analyzer where available; otherwise derive only the conclusions the records support. Static CPM is the longest duration-weighted dependency path with unlimited resources. An Observed execution path also accounts for actual same-core predecessors and gaps. A model omitting inter-rank readiness is not a distributed latency bound.

For consumer C and its direct producer set, fold all physical producer blocks:

```text
E = maximum producer execution end
F = maximum producer FIN observation
D = minimum consumer dispatch
S = minimum consumer execution start

S - E = (F - E) + (D - F) + (S - D)
```

These endpoints are diagnostic envelopes; extrema can belong to different physical rows. Use per-row event/occupancy evidence for causal attribution. If `D < F`, staging can make the middle term negative. Do not clip it and sum the rest as removable overhead.

Distinguish final producer completion/FIN observation, ordinary-ready dispatch delay and post-dispatch pickup. Investigate compatible physical-core occupancy through the actual start before naming a blocker. Temporal proximity, phase counters or a busy wrong-type core are insufficient. If already-dispatched work waits while compatible groups are idle, use [placement controls](optimization-methodology.md#identify-runtime-placement-with-the-right-evidence); an idle interval alone is not a promised speedup.

Report each path contribution separately from its full wall span. Do not sum parallel tasks or normalize whole-operator FLOPs by one worker duration. A noncritical branch can still matter through resource contention.

## Audit dependency reduction without deleting lifetime guarantees

Deduplicate direct edges by producer/consumer identity and inspect their sources. Structural transitive reduction can identify ordering candidates, but allocation-creator edges also protect lifetime. Preserve creator retention unless exact owned byte ranges, a compatible reuse generation and full incoming/outgoing proof establish an equivalent ownership contract.

Compare structural and dataflow-aware reductions if supported. An empty structural reduction is not proof that every lifetime edge is necessary; a cycle/fallback warning can invalidate a tool's simplified output even when its process exits successfully. Check the actual graph mode and warnings.

Distinguish ready work with unused compatible resources from a graph with no ready work. Fewer edges do not prove more overlap or a faster entry. Use [016](../016-dependency-graph/SKILL.md) for a source edit and [018](../018-scratch-lifetime/SKILL.md) for allocation retention.

## Compare per-pass IR and final lowering

On a compatible installed PyPTO API, a diagnostic compile can enable explicit pass snapshots while preserving the entry's original configuration. For example, where the configuration is a dataclass and these APIs exist:

```python
from dataclasses import replace
from pypto.ir.pass_manager import PassDumpLevel

compiled = kernel.compile(
    *sample_args,
    config=replace(existing_config, dump_passes=PassDumpLevel.EXPLICIT),
)
print(compiled.output_dir)
```

This is a compiler API example, not a runner contract. Inspect the actual signature/configuration type first. Use the compile result's actual output location. Specialization alone need not execute passes, and lowering alone need not write snapshots; do not run the full compile pipeline twice merely to obtain both.

Match passes by name, since numbering can change. Preserve original diffs before filtering paths/timestamps. Include Python-form snapshots as well as textual/native IR. Locate the first change in dtype, stride/layout, allocation, copies, task submission or event synchronization, then inspect final native output and orchestration. A missing address report under a different planner is not automatically a compile failure.

If all kernel, orchestration, descriptor, launch and runtime behavior is unchanged, a spelling rewrite supplies no established execution saving. Equal kernel text alone does not rule out a graph change. If the emitted loop/unroll structure differs from the intended change, diagnose that first rather than blindly sweeping parameters.

## Measure a known stage in context

Use installed runtime tagging or an explicit narrow adapter at the original caller. Choose one intended layer/occurrence; reusing a tag across all layers can merge them into one large window. If a diagnostic requires generated-code edits, isolate that artifact and confirm the replay actually rebuilds the modified code.

```text
stage window = last tagged finish - first tagged dispatch/start (state which)
finish delta = current stage finish - preceding stage finish
```

A stage running from 20 to 120 us after a predecessor finishes at 100 us has a 100 us own window but a 20 us finish delta. Early staging can widen the dispatch window without widening execution. Remove tags/probes and rebuild from the intended source before final ordinary timing.

## PMU and in-core collection

Enable counters through the actual installed runtime or profiler's supported diagnostic interface, preserving input/device/launch settings. Resolve output from that run. Some runtime revisions disable pending/speculative staging under PMU or add scheduler-hot-path work at higher collection detail. Compare matched modes; a slower capture need not invalidate a profiling-off win.

For a busy task:

- High read-transfer activity: count repeated KV/weights, scales, quantization and actual contiguous bytes before increasing tiles.
- High write-transfer activity: inspect intermediates, output packing, fragmented stores and required public publication.
- High Vector with low Cube: inspect scalarized transforms, reductions and AIV ownership rather than assuming GEMM limits the operator.
- Both engines underused: inspect instruction dependencies, event waits, actual trip counts and buffer reuse.

Use target-calibrated counters. Hit/(hit+miss) need not be a byte hit rate when event granularities differ. Scalar cycle probes timestamp issue unless an appropriate completion dependency exists. Counter overlaps cannot be summed into a critical path.

For simulator analysis, select the exact generated function and corresponding IR, build a standalone case with the matching ISA/architecture, then collect with the installed operator profiler. Wire representative dynamic bounds, tail scalars, index buffers and control tensors in that diagnostic case. Inspect the actual export manifest, expected Cube/Vector instructions, useful iterations and each intended AIV branch. No-work or wrong-architecture traces cannot rank candidates. Simulator cycles do not reproduce full multi-core scheduling.

For native phase probes label issue/drain/barrier-arrival/barrier-release semantics, verify clock comparability, give each core/invocation exclusive storage and audit the raw tensor/scalar ABI. Do not insert barriers solely to make a probe easier to read or modify the production operator to make a synthetic trace busy.

## Throughput and the minimum result

For GEMM use per-device useful `2*M*N*K` and invocation span `max(end)-min(start)` across all participating rows. Match compute peak to actual SKU, dtype, dense/sparse mode and device/DIE scope. Count padded work separately. Logical-byte rate is not measured HBM bandwidth; cache, repacking, rereads and write allocation matter.

Return an exact task/source table with path contribution, stall type, work/bytes or pipe evidence, next numbered skill and its predicted observable effect. Preserve unavailable fields and capture limitations. Then measure the original target using [the declared contract](measurement.md); profiling explains the trial and does not replace its acceptance.
