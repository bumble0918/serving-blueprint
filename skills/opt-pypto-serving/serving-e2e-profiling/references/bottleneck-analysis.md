# From an End-to-End Trace to an Experiment

Start from a real request's arrival, admission, prefill, first-token output,
decode intervals and completion. Separate service-side and client-side clocks
and boundaries. Correlate batches and model calls before assigning a request's
latency to a kernel. Model spans can include device execution and host waits.

Partition actual calls into pure P, pure D, mixed target and draft/restore as
appropriate. Preserve call counts, valid B/R, per-request counts/positions and
shape skew. A mixed case name, total batch size or a few tail events do not
establish complete mixed coverage. Independent rank clocks and overlapping span
unions cannot be added into a global time budget.

| Observed interval | Evidence to check | Candidate direction |
| --- | --- | --- |
| Long request queue | Capacity/admission, scheduler fairness and actual in-flight work | Queue/backpressure, batching or capacity policy |
| Many tiny prefill forwards | Effective chunks, host submissions, padding and real state boundaries | Budget/chunk choices and model execution efficiency |
| Long mixed steps delay decode | Request makeup, long-P work, MTP width and output completion | Stage-aware kernels and scheduler tradeoffs under the same request contract |
| Gap before bind/submit | Future waits, locks, preparation, validation and snapshots | Host pipeline and critical preparation |
| Gap after submit before execution | Admission, predecessors, resource/dependency state or errors | Runtime/queue diagnosis, not blind in-flight increases |
| Persistent reset preparation/copy | Window size, overwrite coverage, signal retirement and failures | [Profiling guide](../../../../methodology/diagnostics/profiling-and-trace-guide.md) with clean A/B |
| Device work or internal gaps | Task graph, compute/memory, handshakes, TP and useful rows | Operator decomposition, granularity, layout, fusion and pipeline |
| Late output after completion | D2H, full logits, CPU sampling, detokenization, SSE and retirement | Compact outputs, sampling and noncritical cleanup with ownership proof |
| Prefix enabled but slow | Real reused length, snapshot transfers, COW and hit rate | State maintenance and reuse boundaries |
| High MTP overhead | Propose/teacher/verify/restore counts, acceptance and CPU probabilities | Draft/verification and synchronization, preserving required speculation |

For each conclusion include artifact/input identity, event IDs/window,
denominator/coverage, hypothesis, counterexample, confidence and one isolated next
measurement. Host-only evidence cannot identify a particular device kernel as
the main hotspot. Device activity may be padding, small tasks or synchronization.

Use a bounded diagnostic that retains the problem; formal A/B still uses frozen
requests. Deliberately staggered arrivals may test fairness or mixed behavior,
but are separately labeled functional diagnosis, not an added benchmark case.

If a task provides Serving Blueprint, consult
[symptom-routing-tree.md](../../../../methodology/diagnostics/symptom-routing-tree.md)
and the optimization patterns
[decode-pipeline.md](../../../../scenarios/serving-optimization/patterns/decode-pipeline.md)
and [state-churn.md](../../../../scenarios/serving-optimization/patterns/state-churn.md)
for applicable host mechanisms. For device detail use [guided kernel methodology](../../../../methodology/SKILL.md),
especially its profiling and resource-lifetime procedures. Those local tools do
not replace cross-layer attribution.

After compatible wins are combined, remeasure and check for a new bottleneck.
Reuse a complete current trace when identity and scope match; revisit it after
structural, batch-layout, chunk or state changes. Capture repair is not model
optimization and does not lower performance acceptance.

For heap allocation/retirement failure, use the kernel collection's
[scratch lifetime and runtime capacity](../../../../methodology/kernel-playbook/06-dependencies-capacity-and-comm.md).
Join first errors, scope stats, actual B/R and generated code across all ranks.
Partial stats do not prove a complete trace, a permanent deadlock or a real peak.
This diagnosis can precede quality admission; after repair, revalidate affected
behavior and capture the normal path. Failure waits are not a valid steady-state baseline.
