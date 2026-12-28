# Serving Validation & Profile Checklist

## Seven Core Serving Invariants

1. **Unique request identity**: Every executable request has a unique ID and explicit token/lifecycle state (queued, running, paused, finished, cancelled, failed).
2. **Pre-reserved admission**: The scheduler hands requests to the executor **only** after their resources (KV blocks, slots, comm buffers) are reserved.
3. **Batch metadata consistency**: Batch metadata submitted in a step matches the actual bound input tensors and active rows.
4. **Single-commit token emission**: Each token is committed, sampled, and emitted **at most once**.
5. **Guaranteed resource release**: On completion, cancel, or failure, exclusive resources (KV blocks, slots, temp uploads, leases) are released after in-flight accesses drain.
6. **Compatible-only prefix reuse**: Prefix cache hits apply only when request semantics and execution config match completely.
7. **Reproducible metric boundaries**: Time windows, units, denominators, warmup, and aggregation rules are frozen and recomputable.

## Clean A/B vs Diagnostic Profiling Rule

```text
profile run  (STRACE / serving trace / swimlane ON)  → diagnosis & hypotheses ONLY
clean run    (profile & STRACE OFF)                   → formal TTFT / TPOT / ITL / throughput / goodput
```

- **Never** submit a profile run as formal performance evidence, and never subtract estimated profiling overhead from a measured result.
- **Evidence states**: `complete` (Host structure, expected ranks, clock domain, identity, and correlation intact — still does not prove device bottleneck or candidate win), `partial` (explicit missing ranks/events), `invalid` (run/clock/unit mismatch), `failed` (start/write/close/merge error).
- **Retain raw artifacts**: Serving fragments, rank Host STRACE logs, converted swimlanes, merged trace, manifest, source/build/model/weight/runtime identities, rank-to-device map, profile level/window, warmup/workload ID, lost/overflow/exception/flush status, and falsifying checks.
- **Pre-attribution check**: Same run for serving + native traces, warmup excluded, all expected ranks accounted for, `request → batch → invocation` join verified, mixed batch row map intact, P/D/draft/verify/restore separated, clock domain + units + loss count recorded, Host waits not labeled device compute, all fragments flushed on exit.
