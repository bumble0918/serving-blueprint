# Symptom Routing Tree

First confirm: ready requests exist (not cold load/compile/idle/slow client), `submission_valid` passed, P/D mode (`pd-hybrid` vs `pd-disaggregated`) is frozen, and diagnostic profiling is OFF for formal scores.

## Symptom → First Evidence → Next Check

| Symptom | First Evidence | Next Check |
| --- | --- | --- |
| **TTFT high / wait before first schedule** | `route`, ready, admission, Prefill budget, P/D transfer & cache hit | Check admission queue, chunking, and P/D state recovery (`validation/performance/serving-benchmark/analysis.md`); separate `pd-hybrid` contention from `pd-disaggregated` handoff |
| **Decode idle / many in-flight, low commit** | Timeline: `ready → prepare → submit → device → publish → reclaim`, effective B | 5-way branch: (1) idle before `submit` → tokenize/metadata/readback/state prep; (2) slow inside `submit` → graph build/upload/frame wait/admission; (3) post-submit wait before device start → queue/predecessor/scheduler; (4) internal device gaps → chip critical path; (5) late next step after device end → publish/sampling/reclaim. See [pypto-simpler-runtime.md](../hardware-invariants/pypto-simpler-runtime.md) |
| **Short-output ITL tail / slow final chunk** | EOS, sampling, detokenize, reclaim, client drain | Separate fixed teardown/publish wait from steady-state decode step time; check full-history decode/copy |
| **Prefix hit high in client, low on server** | Cache bust, block boundaries, snapshot save/restore, P/D state, eviction | Theoretical client prefix hit rate ≠ server-side KV hit rate; verify skip-compute, COW/snapshot cost, and eviction contention |
| **Concurrency ↑ → errors / cancels ↑** | Per-request error, reject, timeout, high-water mark, valid denominator | Check admission limits, slot/KV exhaustion, and per-rank memory decomposition (weights + KV + recurrent state + workspace + compile cache, not just free HBM) |
| **State churn / request enter-exit overhead** | Per-step CPU↔Device vs Device↔Device bytes, calls, waits, owner map | **5-way state-churn tree**: (1) whole state passes through CPU → remove readback/upload; (2) big device-to-device compact → stable physical slot + indirect map; (3) heavy zero-init → lazy/on-demand clear only if old bytes provably unread; (4) low bytes, high time → alloc/lock/sync/temp buffer/Python overhead; (5) indirect addressing expensive → copy small active index or keep compact fallback |
| **Mixed prefill hurts decode** | Compare pure decode vs mixed batch execution graph & active rows | Check actual rows/chunks, not just scheduler label; see [pypto-serving-patterns.md](../serving-patterns/pypto-serving-patterns.md) for near-complete filtering |
| **Comm stall / rank skew** | All ranks, message/epoch, enqueue & deps | Fastest rank never represents distributed step completion; check empty-owner ranks and `defer_wait` in [06-dependencies-capacity-and-comm.md](../kernel-playbook/06-dependencies-capacity-and-comm.md) |
| **Kernel bottleneck on critical path** | Validated swimlane, FIN/dispatch/start, core occupancy, PMU | Route via [01-bottleneck-and-measurement.md](../kernel-playbook/01-bottleneck-and-measurement.md) (`kernel-playbook/01`–`06`); distinguish task-duration sum, per-core union, and invocation span `max(end) - min(start)` |
| **Compile / runtime exhaustion or timeout** | First causal error (not trailing empty-output assert), IR, ring heap, task/dep/TensorMap peaks | Check scope/creator retention, transitive edges, launch grid widths, and DFX-vs-normal pool pressure; see [ascend-compiler-and-abi.md](../hardware-invariants/ascend-compiler-and-abi.md) & [06-dependencies-capacity-and-comm.md](../kernel-playbook/06-dependencies-capacity-and-comm.md) |
| **Accuracy / state corruption** | L1/L2/L3 diff, input/state digests, first diverging intermediate | Isolate kernel math vs weight/quant vs cache/state vs tokenizer/template vs sampling/EOS vs scheduler; use `validation/accuracy/layered-precision-verification.md` |

## Host / API Overhead Checks

Separate tokenizer, chat template, event queue, full-history decode, thread switching, slow SSE consumer, and real NPU waits. Host wait does not prove Host bottleneck; device busy does not prove useful compute.

## Initial Fixed-Length Dev Benchmark Scan Matrix

Before low-load/normal-load gates (user-supplied specs override defaults):
1. `concurrency=1`: inputs `{128, 256, 512, 1024}`, output `64`
2. `concurrency=4`: inputs `{256, 512, 1024}`, output `128`

Always verify `submission_valid`, error/cancel/incomplete counts, actual input/output tokens, and cache warmth **before** reading latency/throughput numbers.
