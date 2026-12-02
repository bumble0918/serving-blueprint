# Optimization Methodology: Choose the Decision Layer

Use this reference when selecting the first experiment or interpreting an apparently contradictory result. It distills the supplied full performance methodology into the existing skill mechanisms. It adds no separate algorithm, schedule or execution skills: those are decision layers used to select a numbered skill from [the index](../index.md).

## Stabilize the comparison before attributing a cause

First compare repeated runs of the same compiled candidate on the same allocated devices, with identical frozen inputs, state/reset policy, warmup, sampling and profiling mode; retain the task's actual timer/verifier. Check executable/build identity, generated orchestration, launch arguments and active routes, not just the Python source revision.

If nominally identical runs disagree materially:

1. Retain both runs and distributions. Check device co-tenancy, clocks/power/thermal state where observable, host/rank startup, cache refresh/residency, mutable state, toolchain/build mismatch and diagnostic instrumentation.
2. Establish whether the variation occurs within rounds, between process starts, between ranks or only under profiling. These are different comparison failures.
3. If matched scheduler-detail records show already-dispatched work waiting while compatible groups are idle, investigate placement as a hypothesis using [001](../001-trace-bottleneck-analysis/SKILL.md). Idle cores of the wrong type, unpaired MIX resources or groups waiting on true data dependencies are not placement opportunities.
4. Keep kernel tuning conclusions provisional until controls distinguish code benefit from the unstable baseline. Do not relabel the favorable run as the candidate's expected performance or repeatedly rerun only one arm.

Two different latencies from an identical binary do not prove a runtime-policy defect. Conversely, agreement between two runs does not prove the absence of placement sensitivity. A shorter kernel can change the probability of an unfavorable schedule even when its neighbor's binary is unchanged. Use repeated balanced-order controls and retain real deployment variance in the result.

## Choose algorithm, schedule or execution

Once the comparison is usable, identify the saturated resource, the region's Observed-path contribution, and any contention it creates for critical work. Then classify the variable you can actually change:

| Decision layer | Controlled variable | Evidence before editing | Existing skills |
| --- | --- | --- | --- |
| Algorithm / work | Useful elements, duplicated transforms, pass count, reduction structure or permitted numerical computation | Logical versus useful work, producer/consumer inventory, cast graph and actual loop trip counts | 003–006, 007 for a removed pass, 015, 021–022 |
| Task schedule | Host/program boundaries, task groups, worker/lane geometry, readiness edges and dispatch hints | Submit counts, complete graph, task granularity, FIN/dispatch/pickup intervals and physical-core demand | 002, 007, 010, 016–020; 013 for a warm's anchor |
| In-core execution / transfers | Operand loads, memory space, live buffer lifetime, fragment geometry and supported instruction path | Generated load/store ledger, pipe trace, Mat/Acc/Vec report and target transfer rules | 008–014; 003 for reuse and 009 for event ownership |
| Runtime placement diagnosis | No source-level core-placement control is assumed for the selected runtime | Repeated matched runs plus evidence of ready/dispatched work and compatible idle resources | 001; preserve evidence when the cause is beyond the operator |

A change can span layers: widening a tile can reduce repeated preprocessing, alter wave count and grow live storage. Classify the actual experiment, isolate independent controls, and label combined results. This table routes work; it does not replace the mechanism boundaries in the index.

A region outside today's dependency critical path can still occupy cores, bandwidth or heap needed by the critical branch. Do not promise a wall gain from its local speedup without that mechanism, but do not assume its contribution is always zero. Recompute the Observed path and contention after a change.

## Count work and inspect lowering before device sweeps

For the proposed hot path, record allocated capacity, logical elements actually processed, useful elements, loop trip counts, pass count and bytes by input/output. Use the real short/long/mixed contexts: a loop justified as a repeated scan may execute only once at short history. An additional max/normalization pass can then add work instead of removing it.

Compare generated PTO/native code for arithmetic and transfers, then orchestration, dependency graph, tensor descriptors, launch configuration and relevant runtime options. If all executable behavior and inputs match, a source spelling change has no established hardware-work saving. A later timing difference needs a variance/control explanation. Equal kernel text alone does not rule out an intentional graph or launch change.

For a source rewrite already lowered to the same reciprocal/broadcast sequence, stop the numerical micro-optimization and choose another supported mechanism. For different lowering, state what disappeared: an operation, a scan, a load, an initialization, a submission or a dependency delay. Do not claim a compiler improvement from source brevity.

## Route the additional techniques without duplicate skills

| Technique from the methodology | Mechanism to preserve | Skill that owns it |
| --- | --- | --- |
| Quantize at cache publication instead of rescanning history | Quantization for one row must depend only on that row and fixed parameters; publish payload/scale together and invalidate on overwrite | 003; use 011 for representation propagation and 015 for numerical proof |
| Reuse a producer-loaded tile for amax | The reduction must see exactly the same values and narrowing boundary as the removed pass | 007, with reduction mechanics in 006 |
| Divide small coefficients before broadcasting | `(a*A+b*B)/d` to `(a/d)*A+(b/d)*B` reduces divide extent but changes rounding, exceptional-value behavior and possibly overflow | 015 |
| Split a shared join into per-writer readiness | Each consumer waits for its real writer; the public stage completion still joins all mandatory writers | 016 |
| Coalesce host program submissions | Inline compatible work in one per-rank callable while keeping standalone wrappers, state and completion contracts | 002; host latency remains distinct from device task time |
| Retain QK's KV for delayed PV | Same AIC can read the retained Mat tile after the consumer lag, with enough slots and final-reader protection | 003 for reuse, 009 for the ring, 008 for the budget |
| Group token tiles around one weight panel | Preserve useful work and output owners while amortizing one operand load across more tiles | 002/003; do not infer a bigger Cube tile |
| Omit a dead zero fill | Every byte the removed fill initialized must be overwritten before any read on every eligible fast-path branch | 022 |
| Fuse publication into a producing stage | Keep transport visibility and epoch-specific handshakes; compare against separate schedule/fusion controls | 007/020 |
| Keep a residual stream wide across stages | A numerical/interface migration across every reader/writer, not an automatically equivalent removal of BF16 narrowing | 015; only under the task's permitted numerical contract |

## Distinguish a transfer from a required communication mailbox

Enumerate generated steady-state loads/stores as `(source range, destination memory, logical bytes, actual reader, completion/event)`. Two loads of the same source are candidates only if one retained value is accessible to both readers for the necessary lifetime.

A separate Cube/Vector task topology can require a GM mailbox because the consumer cannot directly address the producer's private storage. Preserve that transfer unless a supported MIX/C2V/V2C or other explicit handoff implements the same ownership, visibility and completion protocol. Cross-core movement is not universally forced through GM; a direct channel is not free or automatically supported either. Narrow a required mailbox and overlap it where legal rather than simply deleting it.

Label byte savings as logical GM-to-L1/UB requests until physical HBM traffic is measured or independently modeled. A removed request may have hit L2. Lower static load-site count is not a runtime transaction count; count dynamic iterations too.

For a retained buffer, record both useful lifetime and opportunity cost. More Mat residency can prevent a wider tile, deeper pipeline or concurrent scope; test every TP/shape reached by the shared implementation, and report unmeasured configurations explicitly.

## Identify runtime placement with the right evidence

A historical HCA investigation in the supplied methodology reports three level-4 makespans of 762.46, 882.94 and 866.86 us for one baseline with 34 matching generated kernel binaries, the same card and frozen data. The slow capture includes eight dispatched CMP blocks waiting while eight complete MIX groups are idle for a reported 122.68 us. These are source-reported diagnostic observations, not profiling-off benchmark samples or a reproduced placement repair.

A plausible mechanism is a ready block bound to a pending slot on a busy core, unable to move when another compatible group becomes idle. To distinguish that from readiness, thread timing and core-availability alternatives, retain an event chain with:

```text
run / rank / epoch / task / logical block / physical core
ready enqueue -> scheduler batch pop -> claim or requeue
-> pending-slot choice -> dispatch -> execution start -> completion
```

Use matching clock domains or supported conversion, and correlate compatible resource availability during the waiting interval. Ordinary scheduler phase counters and task-timing slots do not, by themselves, expose every placement decision or causal task identity. Use existing event logging when available; when the necessary scheduler evidence is unavailable, preserve the validated reproducer and state the attribution limit.

A long idle interval is an observed opportunity bound, not a realized speedup. Without a controlled alternative placement/runtime experiment, do not subtract it from wall latency, promise the corresponding gain, or insert arbitrary operator barriers to hide it. A targeted launch/admission change in 002 can still be tested as its own measured tradeoff; it does not prove that the runtime policy was fixed. Runtime source changes and external issue publication remain subject to the task's scope.

## Treat profiling as a separate experimental condition

On the runtime revisions described by the supplied methodology, PMU disables pending/speculative early dispatch, and scheduler collection adds work to completion/dispatch hot paths. Other revisions can behave differently; resolve this behavior from the selected runtime before interpreting overlap.

Therefore:

- A profiling-off benchmark win can coexist with a slower diagnostic capture. The capture explains its own schedule; it does not reverse the benchmark result or prove the same mechanism under normal execution.
- Compare like with like: control/candidate with profiling off for promotion, and matched diagnostic modes for explanation. Retain discrepancies instead of selecting whichever metric favors a candidate.
- A shorter maximum-worker duration can coexist with a longer invocation window because the workers start farther apart. Report execution duration, start spread, invocation span and requested caller latency separately.
- A lower busy percentage may mean less useful work, worse overlap or a larger denominator. Use a work/pipe argument before interpreting it.

Use [the profiling playbook](profiling-playbook.md) for capture levels, row validation, timing slots and in-core controls.

## Accept the change at its declared layer and target

| Layer | Mechanism evidence | Correctness obligation | Promotion evidence |
| --- | --- | --- | --- |
| Algorithm / work | Numeric useful-work/pass counts plus a real lowering difference | Original numerical gates, cast/scale contract, active/inactive state | Clean original-target comparison and short/long/mixed coverage |
| Task schedule | Intended graph/launch difference and correctly classified gap | Required reachability, retention, output fan-in and epoch protocol | Balanced-order profiling-off comparison; disclose placement sensitivity |
| In-core execution | Generated dynamic load/store ledger, relevant pipe change and actual memory report | Last-reader/overwrite proof, tails, slot credits, supported layout | Caller timing plus per-configuration budgets and cache-state qualification |
| Placement diagnosis | Matched repeated-run identities and causal event evidence where available | Unchanged valid computation and state | An uncertainty/resource report; no unmeasured speedup claim |

Use removable work and critical contribution to prioritize trials, not fixed gain percentages. Historical 1–5% or 10–60% ranges are observations of particular cases, not upper bounds, success criteria or permission to stop a useful search. Scheduling changes can expose a different limit, and off-path work can matter through contention.

Remeasure the previous winner and any combined candidate under a common current baseline. Different contexts, TP configurations, commits, cache states and sampling modes do not form additive percentages. A correct but noisy, neutral, stage-only or capacity-only result is useful evidence when labeled accurately; it is not an operator performance win.
