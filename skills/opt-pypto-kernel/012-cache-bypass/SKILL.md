---
name: 012-cache-bypass
description: Test PyPTO kernel cache bypass for stable streamed tensors that evict useful data, verifying the backend effect and coherence contract.
---

# Preserve Reuse by Bypassing Streamed Weights

## Use when

A large weight stream has little useful reuse and pollutes L2 needed by nearby stages.

## Procedure

1. Establish the reuse window and total streamed working set in the real caller. A single warmed microbenchmark can hide eviction.
2. At the reading scope, try `pl.set_cache_policy(weight, pl.CachePolicy.BYPASS)` on one eligible tensor set. Verify support and uncached-alias semantics on the selected backend.
3. Keep input bytes, layout, tile and scheduling fixed. Compare normal and bypass loads on identical data.
4. Inspect whether the reusable downstream stage improves, not only the streaming load itself. Avoid bypassing weights whose repeated reads benefit from L2.
5. Combine with layout or prefetch only after independent controls.

## First experiment: one streamed tensor set

Hold bytes, layout, tile, pool and early-staging policy fixed, then add bypass at the scope that actually reads the immutable weight. Inspect the generated load path to verify the policy landed. Benchmark the full reuse window containing both the streaming stage and the later data that should stay cached.

**Expected signal:** the downstream reusable stage improves or full latency drops without a larger streaming penalty. **Counterevidence:** a faster isolated streamed load but a slower caller, or weights reused enough to benefit from normal L2 allocation. An NZ+bypass combination needs separate layout controls in 011.

See [three distinct residency mechanisms](../references/history-lessons.md#three-distinct-residency-mechanisms). Device-resident inputs in 023 can still populate or bypass L2; these are independent decisions.

## Correctness and validation

The bypassed storage must satisfy the backend alias/coherence contract, including no concurrent writes through another alias. Test the requested operator and repeated calls; include a larger caller only when the task covers that reuse window. Historical combined gains with a scheduling change do not establish an isolated bypass gain.

## Scope and related skills

Cache bypass avoids pollution. Cache warming of reusable weights is 013, and byte layout is 011. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S3 performance guide; commit [5de633f6](https://github.com/hw-native-sys/pypto-lib/commit/5de633f65746af72b615a24ec510b24f67c4ae2f) adds bypass to Qwen3 projections and LM head; [f1367920](https://github.com/hw-native-sys/pypto-lib/commit/f1367920c644bea1b1999b2444ed4535417ed8aa) reports a combined measurement. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
