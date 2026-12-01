---
name: 021-exact-topk
description: Optimize exact score and TopK selection in PyPTO kernels with balanced chunks, bounded candidates and preserved score-index ordering.
---

# Pipeline Exact Score Selection

## Use when

Score computation, histograms, local selection or final ordering dominate a long-context indexer.

## Procedure

1. Write the exact selection contract: K, score dtype, masks/sentinels, NaNs, stable tie comparator and index order. Check the selected version; historical V4 and V4.1 tie policies differ.
2. Separate score scheduling chunks from selection leaf size. Small score chunks can balance workers while a larger leaf amortizes exact selection overhead.
3. Where applicable, keep each partition's local top K and merge candidates with the same global comparator. Prove that discarded entries cannot enter global top K, including ties; do not replace exact selection with an approximate threshold.
4. Pipeline score panels and selection only with explicit readiness and scratch ownership. Use private request/cohort buffers if buffer-wide producer tracking otherwise delays independent selection; join all final writers.
5. Vectorize histogram and final merge work, use independent histogram accumulators, and hoist invariant visible lengths. Bound count widths and use sufficiently wide address arithmetic for long caches.
6. If using block maxima or threshold filtering, prove conservative bounds and complete fallback handling. Keep dense score outputs when callers request them; eliminating an intermediate cannot remove a public result.
7. Compare score, selection, full Indexer and caller spans separately; tune short and long routes under an explicit guard.

## First experiment: decouple score chunks from selection leaves

Keep K and the comparator fixed. Let bounded workers score smaller useful chunks into an exact-selection leaf; do not force score load balance to use the same chunk as the sort/merge leaf. Use `ceil(valid_candidates / leaf_width)` for the final partial leaf and initialize its unused candidates with the required sentinel.

For local-top-K merging, every discarded element has at least K elements ahead of it in its own partition under the same total score/index order, so it cannot enter the global top K. This proof needs one consistent tie comparator and the defined special-value policy. Stable equal-score ordering and score/index pairing must survive every merge.

**Expected signal:** a shorter score-worker tail or smaller exact candidate materialization, including final merge. **Counterevidence:** leaf-count floor division, uninitialized tail pairs, dropped dense score output, changed ties, or approximation introduced by thresholding. See [exact selection and tail storage](../references/history-lessons.md#exact-selection-and-tail-storage).

## Correctness and validation

Test equal scores across leaves, fewer than K valid entries, empty/all-masked rows, long-context offsets, non-contiguous pages and mixed lengths. Validate score-index pairing and final order against an independent exact reference. Do not infer full attention gain from an isolated score-select benchmark.

## Scope and related skills

This owns exact selection algorithms and contracts. Generic reduction mechanics remain in 006 and synchronization in 009. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S1 A2/A3 score-chunk versus TopK-leaf case; commits [873aad6f](https://github.com/hw-native-sys/pypto-lib/commit/873aad6fe650e4c6fdefd117361d770616479799), [b67a5fd6](https://github.com/hw-native-sys/pypto-lib/commit/b67a5fd60ccbc1e7451e8b995293c7f1bc76426b) and [bd131558](https://github.com/hw-native-sys/pypto-lib/commit/bd13155800b071edb7449612e5def5ff763a7ffa). See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
