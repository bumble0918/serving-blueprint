# PyPTO Serving Patterns & Counterexamples

> **Historical note**: Model rows below are **historical integration hints, not current `pypto-serving` source truth**. Always verify capabilities against the target checkout's compiled entry points and `AGENTS.md`.

## Historical Model-Integration Patterns

| Model (historical) | Reusable Pattern | Caveat / Boundary |
| --- | --- | --- |
| Qwen3-14B | Prefill, decode, and top-k callables share one persistent L3 `DistributedWorker`; weights & scratch reused across steps | Synchronous `run`; verify decode batch / fixed padding width and sampling shape separately |
| GLM-5.3 | Freeze request order, lengths, and grouped page tables; late-bind real tokens before async decode submit & reclaim | Single owner per buffer slot; decode must continue confirmed prefill/decode positions |
| DeepSeek V4 MTP | Final prefill chunk initializes cross-step resident device state; Host early-prepares ordinary decode and `K=1` | Fused async reclaim depends on `K=1` conditions; larger `K` follows its own state/reclaim protocol |
| DeepSeek V4 DSpark | Separate prefill and decode capabilities, checkpoints, state, speculation verify, and reclaim | Reclaim hinges on `prefill_async` vs compiled `decode_full_fused`; final capture/bootstrap add edges |

*(Omitted: outdated DeepSeek V4.1 "sync executor" claim — check target repo mainline directly.)*

Track four orthogonal capabilities separately with real entry points and triggers: (1) service-level async scheduling, (2) Host early prepare, (3) L3 async submit, (4) independent result reclaim.

## Serving-Side Optimization Counterexamples & Traps

- **Mixed-batch tail latency**: In continuous batching, sorting runnable requests globally by arrival time and truncating to budget *before* checking remaining tokens starves late-arriving near-complete (1–2 tokens left) requests. **Filter near-complete eligible requests first**, then sort/truncate within budget — and track when Prefill resumes so Prefill is not starved.
- **TPOT percentile decomposition**: Compute server-side TPOT only for requests with `O >= 2` output tokens as `(last_token - first_token) / (O - 1)`. Rank requests by **total TPOT** and reuse the **same request selection and interpolation weights** for each component slice; align multi-rank clocks before taking interval unions.
- **Host wall ≫ thread CPU**: Signals **off-CPU waiting** (scheduling, lock contention, runtime sync) — confirm with direct wait evidence before changing code. Do not assign Host wait time to pure CPU or device compute.
- **`stable-task-args` overlap**: Caching ordered argument tuples (keyed by entry, signature, fixed scalars, view addresses/layouts, resident objects, slot generation; invalidated on rebuild/resize/realloc) can dramatically cut bind-callback latency while barely moving step wall time when binding already overlaps device execution. Report hit rate, callback time, step latency, and online TPOT separately.
- **Async closure capture bug**: Replays have mismatched slots when an async closure captures a mutable list overwritten by the next step. Freeze request IDs, order, and slot generation inside the submitted plan; hold buffers/KV leases until device + consumer drain.
- **Incremental output publication**: Passing/copying the entire growing token history makes cumulative copy cost `O(output_len^2)`. Pass only new token IDs + committed sequence index, notify consumers once after a committed group (where compatible with the streaming contract), and preserve multi-byte UTF-8 boundaries and stop-string prefix state. Check whether a faster detokenizer alters streaming chunk boundaries.
- **Incremental Host input prep**: Reuse shared Host buffers and update only active rows + changed page-table entries (after reservation succeeds, including COW replacements). Still initialize tail/sentinel bytes the device reads; verify short/full/out-of-order/cross-page shapes.
- **Async vs sync A/B confound**: If speculative acceptance rate or total forward count changes under async dispatch, replay with fixed batches and state before attributing throughput to overlap.
