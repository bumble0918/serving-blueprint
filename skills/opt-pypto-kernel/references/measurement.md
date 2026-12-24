# Portable Measurement and Baseline Contracts

## Resolve the adapter rather than assuming a runner

Identify the real callable, reference, comparator and benchmark interface. A baseline may be PyPTO, native or another framework; use the same logical work and observable contract and record each implementation's actual compiler/runtime. A source project, model family or benchmark variable is not part of this skill's API.

Freeze public shapes and active work, dtype/layout/scale semantics, mask/causal rules, outputs and state, device/topology, preparation boundary, warmup/rounds, statistic and acceptance. If a task explicitly scores a profiler's task-duration sum, preserve that metric and its attribution filters even though it does not equal elapsed latency. Other timers remain diagnostic supplements.

A new minimal adapter must make asynchronous completion explicit and demonstrate that the timed invocation consumes the intended inputs and produces the checked outputs. Do not change entry, dynamic shape, output publication or initialization merely to make timing convenient.

## Separate timing boundaries

| Metric | Meaning | Limit |
| --- | --- | --- |
| Synchronized host call | Common monotonic start before the prepared call and end after confirmed completion | Includes submission/completion and potentially wait; not pure host compute |
| Device event interval | The interval between actual device events | Check graph replay refresh and event semantics; stale events are invalid |
| Device entry window | First relevant task boundary to final relevant completion in one invocation | Start/finish semantics and included dispatch gaps must be stated |
| Task-duration sum or per-core union | Work intervals selected by a declared attribution rule | Sums can double-count overlap; unions still differ from an entry span |
| Stage window / finish delta | Tagged stage envelope or difference of adjacent completion boundaries | Different quantities when stages overlap or are staged early |
| Simulator / PMU / model estimate | Pipe activity, standalone cycles or a constrained scheduling estimate | Explanatory evidence rather than a production latency measurement |

Do not subtract separately measured medians or add a host span to the device interval it already covers. An empty sample list or successful validation with timing disabled establishes no latency. Preserve direct-process failures and partial capture status.

## Match inputs, state and residency

Freeze bytes/seed and initial state. Explicitly reset or advance state per contract, including communication epochs and dynamic routing. Do not repeatedly benchmark a path that becomes empty after warmup. Graph-only and timing captures may execute the workload more than once; use equivalent starting state or a separately declared reset/epoch protocol.

Distinguish runtime/communication-resource persistence from tensor residency and cache residency. A persistent worker can still upload every tensor each round. A resident tensor can still miss L2. Restoring an output sentinel can itself evict input cache lines. Use resident/refresh/resident controls when diagnosing a cross-implementation cache confound; retain the canonical experiment separately.

Prepare immutable weights once only where the contract permits it. Dynamic weights, scales, metadata and recurrent state must retain update/invalidation behavior. Include packed-layout transformations in the declared preparation or timed boundary. Repacking already packed weights or assuming a contiguous slice has zero storage offset can invalidate a native control.

For distributed data, retain rank-to-device ownership and raw start/end plus duration. Per-round rank maximum and global earliest-start/latest-end are distinct; the latter requires a common clock. Launch skew can dominate waits without proving poor network bandwidth. Never subtract estimated skew from the formal latency and call it a speedup.

## Prioritize experiments without changing the workload

Inventory actual occurrence counts and non-overlapping phases. Preserve packed request skew, active rows, per-request positions, owners, context lengths and token counts; equal batch labels do not imply equal available parallelism.

If fraction f of one matched, non-overlapping path accelerates by s and every other cost remains unchanged, the ideal overall speedup is `1 / (1 - f + f/s)`. Record the denominator and confidence for f. Overlap, queueing, contention and bottleneck movement can invalidate the model. Do not multiply independent kernel ratios or use an average-path model to promise a percentile TTFT/TPOT improvement.

Choose the next probe by expected exposed benefit, relevance and verification cost. Compile/resource-screen before expensive device work where practical. A plateau requires relevant high-priority mechanisms to be tried or excluded with evidence; time exhaustion is not a platform limit.

## Portable comparison records

The shared [compare_results.py](../../../scripts/compare_results.py) uses only Python's standard library. Run it from the Blueprint repository root:

```bash
python scripts/compare_results.py --baseline before.json --candidate after.json
```

Each input contains a nonempty `records` list. Use one record per case:

```json
{
  "records": [{
    "case": "projection-tail",
    "source": "revision-or-source-hash",
    "comparison": {
      "scope": "complete prepared operator call",
      "workload": {"m": 17, "n": 256, "k": 512},
      "inputs": "frozen-input-and-state-identity",
      "reference": "independent-reference-identity",
      "acceptance": {"rtol": 0.001, "atol": 0.001},
      "platform": "actual-SKU-and-topology",
      "device": "verified-physical-device-identity",
      "toolchain": "compiler-runtime-identity",
      "metric": "declared-call-latency",
      "unit": "us",
      "warmup": 5,
      "cache_policy": "actual-refresh-and-residency-protocol"
    },
    "validation": {"passed": true},
    "samples_us": [10.0, 10.2, 9.8]
  }]
}
```

These values illustrate schema, not workload, thresholds or sample-count defaults. Both comparison objects must match exactly, including added fields, while each `source` identifies its own variant. Keep tile/pool/planner choices outside `comparison` when those are the independent variables. For a cross-framework experiment, record the fixed pair of respective environments in a structured `toolchain` value in both files; do not pretend both used the same compiler. Include cache state, repetition/state policy and output-publication rules as additional shared fields when relevant.

The helper rejects failed validation, duplicate case IDs/JSON keys, nonfinite/nonpositive samples, mismatched contexts/case sets/sample counts and output paths that overwrite its inputs. It reports median ratios and p10/p90 without inventing an aggregate score. It cannot prove device ownership, semantic correctness or statistical significance; its validation field records an externally established check. For a task using mean or another primary metric, retain that original result and label this median report as supplementary.
