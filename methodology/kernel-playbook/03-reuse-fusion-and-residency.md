# 03 — Reuse, Fusion & the Three Residency Mechanisms

## Three Distinct Residency Mechanisms

Never conflate L2 policy, L2 warming, and GM lifetime:

| Mechanism | Scope Changed | Key API / Provenance | Required Control |
| --- | --- | --- | --- |
| **L2 cache bypass** | Whether streaming loads populate L2 | `pl.set_cache_policy(w, pl.CachePolicy.BYPASS)` (`5de633f6` combined with `f1367920`) | Fixed bytes/layout/tile; benchmark full reuse window (not just isolated load); check no-concurrent-write/alias coherence |
| **L2 cache warm** | Optional async GM → L2 warm before consumer | `ctx = pl.prefetch.make_context()`; `pl.prefetch.async_prefetch(flat_w, ctx)` | No-warm vs useful-set vs anchor placement; include intervening eviction |
| **GM resident inputs** | Device GM allocation lifetime across host dispatches | Stacked-resident upload (`a8a2cb2d`) | Refresh → resident → refresh; separate initial upload, `bind.args`/H2D, device time, E2E |

- **SDMA warm rules**: Pure cache hint writes no tensor — anchor with a real producer `TaskId` and **never** manufacture a fake data edge. Normal correctness must hold if the hint is absent or late. Flat contiguous static regions only (not arbitrary paged/dynamic KV). **Platform boundary**: `edb2d0c9` (a2a3 SDMA `pl.prefetch`) ≠ `a4d4e7ad` (A5 load-based SPMD warm) — never assume cross-platform support.
- **LM-head resident upload (`a8a2cb2d`)**: Marking rank-local LM-head weights resident cut `bind.args` **20.9–24.0 ms → 0.0386–0.0444 ms** and narrowed rank start spread — **binding/H2D savings, not GEMM arithmetic**. Mutable caches require separate reset/readback proof.
- **4-arm control for NZ + bypass**: Always test `ND/default`, `NZ/default`, `ND/bypass`, and `NZ/bypass` separately at fixed tiling so layout and cache policy are not confounded.

## Shared Preprocessing & Bounded Cache Decode

- **Reuse key**: Prove input bytes, masks, scales, rounding, and epoch agree — equal shapes are insufficient. Classify metadata lifetime into: global immutable tables, per-forward position metadata (`00ae220e`, hoisted across 43 layers), layer weights, and mutable state.
- **Packed projection reuse (`7c8de1d5`)**: Reusing quantized KV/Q payload and scales across compatible chunks (and removing a chunk-hidden copy) moved A5 1024-token SWA prefill median **1332.8 → 1165.1 µs** (100 rounds/5 warmups; includes Q-B worker count changes).
- **Cache-decode crossover (`0b128db5`)**: Decoding a bounded packed cache once per invocation and gathering across queries moved A5 TP1 packed-prefill4096 mean **33847.770 → 7893.561 µs**. Compare physical cache rows vs selected demand (full decode pays for unused rows + BF16 scratch); keep selected-only decode for large caches.
- **Write-time row-local quantization (`1cb3e560`)**: Quantizing each new indexer-cache row once into INT8 + per-position FP32 scale removes an **O(history)** rescan every step. Requires row-local independence (not group/history-dependent scales) and atomic payload+scale version readiness across prefill, decode, replay, and overwrite.

## Selective Fusion & Negative Controls

- **Predecessor union rule**: Enumerate **all** consumers and the union of predecessors before fusing. Retaining original BF16 rounding boundaries is mandatory even when the GM round trip vanishes.
- **Late-input regression**: Fusing an early-finishing gather into a query-dependent consumer delays hidden work and can drop `allow_early_resolve` eligibility by adding an unflagged predecessor.
- **Positive example (`5354fd6f`)**: Output-proj/reduction fused with HC post (A5 C1A; also changed reference/error-budget handling — audit under a common contract before attributing).
- **Mandatory revert counterexample**: HC-pre fusion **`77e253ea` was reverted by `f6edcc9e`** due to overall performance regression despite local fusion appeal.
- **Producer-side reduction fusion**: Emit `amax`/stat from an already-loaded tile only if logical extent, dtype/narrowing, and special-value rules match the removed pass (reducing pre-cast wider values ≠ reducing rounded BF16).
