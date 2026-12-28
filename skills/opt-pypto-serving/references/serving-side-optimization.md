# Serving-side optimization

Use this procedure when an existing service misses TTFT, TPOT, or throughput and
the request timeline points to admission, batching, Host preparation, dispatch,
or output delivery. Start with the serving optimization workflow and a current
trace that covers the affected requests. [Serving optimization workflow](../../../scenarios/serving-optimization/workflow.md) · [Trace capture and correlation](../serving-e2e-profiling/SKILL.md)

## Locate the cost on the request timeline

1. For TTFT, separate queue and admission, gaps between prefill chunks, prefill
   execution, and first-token publication. For requests with at least two output
   tokens, divide the first-to-last token window by the number of emitted token
   intervals. To decompose a percentile of this service-side TPOT, rank requests
   by total TPOT and use the same request selection and interpolation weights
   for each component.
2. Align request, batch, invocation, and rank. Identify decode-ready requests
   delayed by other work, then measure the actual pure or mixed batches that
   occupied those windows. Record decode request count, prefill token count,
   active verification rows if applicable, and context length. Use a time union
   for overlapping rank spans with aligned clocks. Partition the request window
   into disjoint intervals before assigning a latency budget.
3. Measure wall and thread CPU time around the same Host stage if preparation or
   dispatch looks expensive. Use both traces to localize time spent off CPU, then
   check whether it coincides with a runtime wait, lock, or thread scheduling.
   Compare real HTTP traffic with an isolated replay when the cost appears under
   concurrency. For a device span on the critical path, continue with the kernel
   skill. [Symptom routing tree](../../../methodology/diagnostics/symptom-routing-tree.md) · [Kernel bottleneck guide](../../../methodology/kernel-playbook/01-bottleneck-and-measurement.md)

## Choose a change for the measured interval

| Observed interval | Candidate and what to check |
| --- | --- |
| Admitted prompts wait between prefill chunks | Allocate this step's token budget to running requests before admitting waiting requests. Check the time between chunks, the first and tail admissions, and the new mix of prefill and decode work. Review TTFT and TPOT together. [Serving checklist](../../../methodology/serving-patterns/validation-and-profile-checklist.md) |
| A long mixed batch stalls streams close to their output limit | Identify near-complete requests before ranking them, then try a bounded number of decode steps ahead of the long prefill. Track the avoided output gap and the extra wait imposed on prefill. Check that prefill resumes when the guard's budget expires. [Serving patterns](../../../methodology/serving-patterns/pypto-serving-patterns.md) |
| A ready batch waits on Host work that can overlap execution | Freeze the next plan's request identities and slot generations, and prepare independent metadata early. Bind actual tokens, accepted lengths and positions when the preceding step commits the required state. Replan on completion, cancel or failure as needed, and hold writable buffers and KV slots through retirement. Measure the exposed gap and overlap. [Async dispatch invariants](../../../methodology/hardware-invariants/pypto-simpler-runtime.md) |
| A decode step rebuilds stable bindings or rewrites unchanged metadata | Reuse parameter wrappers for the same entry, fixed values, buffer identities and layouts. Invalidate when a Worker, scratch, view or communication state changes. For paged KV, publish changed entries after reservation succeeds, including copy-on-write replacements. Keep per-step dependency tracking and completion. [TaskArgs and buffers](../../../methodology/hardware-invariants/pypto-simpler-runtime.md) |
| Results are ready but token events lag | Append new IDs and incremental text to the per-request output queue. Where compatible with the streaming contract, notify once after publishing a committed group. Check order, stop handling, first-token timing, slow consumers and cancellation. [Symptom routing tree](../../../methodology/diagnostics/symptom-routing-tree.md) |

## Verify under the serving contract

- Hold model, device artifact, and actual prompt payloads fixed for a Host-only
  change. Reuse the baseline request order, arrival policy and generation
  settings. Warm the paths under test and measure the same post-warmup window.
- Use targeted replay for the edges the change touches. For async or state reuse,
  compare emitted tokens and committed state with the control. When speculative
  decode is enabled, compare proposals, accepted lengths and committed positions.
  Exercise affected failure, reuse and mixed-batch boundaries.
- Measure the isolated stage and verify the effect on its enclosing batch or
  request. For formal A/B, turn profiling off and report the task's TTFT, TPOT
  and throughput together. Report speculation counts from the measured window
  when applicable. Retain regressions and cases where the targeted shape was
  absent from the workload. [Benchmark procedure](../vllm-bench-perf/SKILL.md)
