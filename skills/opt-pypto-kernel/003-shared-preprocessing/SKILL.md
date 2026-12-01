---
name: 003-shared-preprocessing
description: Remove repeated PyPTO kernel preprocessing across equivalent consumers or cache epochs while proving the shared data, scale and lifetime contract.
---

# Reuse Preprocessing Across Consumers

## Use when

Multiple heads, queries, N tiles or projections repeat preprocessing over identical input bytes and numerical parameters.

## Procedure

1. Identify the reuse key: request, page, head group, expert, quantization group and state epoch. Prove that input values, masks, scales and rounding agree; equal shapes are insufficient.
2. Count repeated work and logical bytes in the existing loop nesting. For example, input quantization inside an N-panel loop can be shared because it depends on M/K, not N.
3. Compare materializing one shared GM result with retaining a bounded on-chip tile or increasing a reuse tile. Include decoded scratch size and the extra shared-result read traffic.
4. Share KV staging across heads or overlapping query windows while keeping each query's QK, causal mask, softmax state and output independent. A request union does not imply identical TopK sets.
5. For shared packed quantization, slice payload and scales together in their own storage units. Preserve group alignment and padded-row coverage. If CP ownership differs, quantize the local query domain once rather than reusing an incompatible remote domain.
6. Measure preprocessing count, scratch peak, consumer readiness and full caller latency. Retune the shared producer's pool if it becomes a bottleneck.

## First experiment: hoist the repeated transform

Write the baseline traversal explicitly: `for consumer_group: preprocess(shared_input); consume(...)`. Move only the preprocessing before that loop, publish its result once, and leave consumers' masks/state independent. Estimate both repeated work removed and the added lifetime of the shared result. Then test the actual shared domain rather than only equal-shaped inputs.

For reuse across layers, classify metadata by lifetime: global immutable table, position-dependent per-forward metadata, layer-specific weights, and mutable cache/state. Hoist RoPE coefficients or index tables only across layers that use the same position/attention kind. Keep standalone wrappers that prepare their own inputs, and invalidate the shared metadata when those inputs change.

**Expected signal:** preprocessing instructions/tasks or loads fall with the number of consumers, without late shared-producer readiness. **Counterevidence:** shared GM traffic or lifetime dominates. For packed caches, compare selected-only decoding against decoding a bounded cache once; a cache-row heuristic needs a measured crossover.

See [sharing and bounded cache decoding](../references/history-lessons.md#sharing-and-bounded-cache-decoding).

## Move row-local preprocessing to cache publication

When each cached row is quantized independently with fixed format, scale rule and rounding, compare quantizing once at cache-write time with re-quantizing the whole history on every score step. The writer must publish payload and its scale as one ready version; readers must wait for that version. Preserve any original BF16 narrowing before quantization.

This requires proof that a row's quantized result is independent of later queries, history extent and other rows. A per-history or per-group scale that changes as rows arrive does not meet that condition. Update decode, prefill, checkpoint/replay, cache reset/overwrite and every consumer together; validate old/new rows, nonzero page mappings and multiple epochs. Report a removed history pass separately from physical HBM traffic or end-to-end benefit.

## Correctness and validation

Test disjoint versus overlapping selections, group boundaries, nonzero query offsets, partial chunks, repeated calls and changed state. Poison unused slots. Shared scratch must survive every consumer, and its next overwrite must follow its last reader.

## Scope and related skills

Reuse removes duplicate computation. Use 007 for producer/consumer fusion and 011 for physical representation changes; do not create separate skills for each reused operator. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S1 M01 and sparse-MLA/C2A/SWA cases; commit [7c8de1d5](https://github.com/hw-native-sys/pypto-lib/commit/7c8de1d59505e25aa1bf13b3f582aaa9ffe19f59) reuses packed projection inputs and removes chunk copies. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
