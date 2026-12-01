---
name: 017-early-dispatch
description: Reduce PyPTO kernel handoff delays with supported early-resolve hints and proof of actual dispatch from the installed runtime.
---

# Stage Eligible Consumers Earlier

## Use when

A consumer has a material handoff gap, and runtime support can stage it before all producer FIN notifications.

## Procedure

1. Capture a validated baseline containing the installed runtime's producer FIN and consumer dispatch/start records. Select the same physical device/rank and semantic occurrence before and after; keep each invocation's epoch explicit. Capture-level names and numbers are runtime-specific.
2. Enumerate every direct producer, including tensor writers and dependency-only markers, and resolve the installed eligibility rule. Some implementations require every non-allocation predecessor to be early-resolvable; a single unflagged producer can then block staging. Do not assume that rule for another runtime without checking it.
3. Distinguish the graph's producer policy marker from actual consumer dispatch; field names and file layout are not fixed. Where FIN means completion visible to the scheduler, ordinary readiness is the maximum required predecessor FIN across all physical blocks. Include implicit/control predecessors; allocation or already-complete sources need an explicit interpretation under that runtime's contract.
4. Prove early staging only when structural eligibility holds and `consumer_dispatch + tolerance < ordinary_ready`. Derive tolerance from decoded clock resolution and conversion uncertainty. If the supported decoder specifies two ticks at frequency f, its time tolerance is `2*1e6/f` microseconds; two ticks is not a universal rule. Report none, partial N/M or full N/N physical rows. Missing required timing makes the claim unverifiable.
5. If eligible producers are missing the policy, add `allow_early_resolve=True` at their verified launch sites while preserving all normal data/control edges. Inspect producer fan-out because the hint affects other consumers too.
6. If already staged early, or all producers are flagged without actual staging, diagnose pickup, queues and resource eligibility rather than adding duplicate hints. Use a PMU-off trace if PMU changes staging behavior on the selected runtime.
7. Verify the source edit appears in a fresh graph, then compare clean latency with an interleaved baseline.

## First experiment: compare policy with actual staging

For a consumer that is not staged early, list all direct producers and the policy of each. Map the missing policy to a source launch, inspect its fan-out, then make one producer-policy edit with all normal `deps` retained. Recompile and verify the generated graph reflects the edit before measuring it.

Compare the same device/rank and semantic occurrence under matched diagnostic settings containing the required timestamps. Keep PMU off when it changes staging behavior. Report physical early rows N/M, FIN-to-dispatch and dispatch-to-start separately. If the consumer already dispatched before ordinary readiness, adding another early-resolve flag does not explain its remaining gap.

**Expected signal:** structurally valid earlier consumer dispatch and a reduced relevant handoff or caller latency. **Counterevidence:** queue pressure, a lost eligibility predecessor after fusion, unchanged actual dispatch, or a gain comparable to baseline drift. See [early staging versus graph order](../references/history-lessons.md#early-staging-versus-graph-order).

## Verify the diagnostic mode preserves the staging question

On some documented runtime revisions, PMU disables pending/speculative dispatch, while scheduler record collection changes the hot path. Resolve the selected runtime behavior and use a matched control with the required event detail for staging proof. If a profiling-off benchmark and an instrumented capture disagree, report the condition change instead of selecting one as the universal result. Keep producer policy, consumer timestamps and public-target benefit as three separate claims.

## Correctness and validation

The hint permits staging; execution still obeys completion dependencies. Test repeated calls and the task's affected graph for queue pressure and liveness; include distributed variants only when they are in scope. Do not disable hints globally to hide an old runtime defect. Small historical changes comparable to baseline drift remain tentative.

## Scope and related skills

This changes staging policy without deleting dependencies. Use 016 for graph changes and 009 for within-kernel events. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S2 early-dispatch and critical-path; S1 runtime early-staging cases; commit [b1f5152b](https://github.com/hw-native-sys/pypto-lib/commit/b1f5152b63725914da7e4ce31fdfc8d7db2e6e34) is a measured but drift-sized historical signal. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
