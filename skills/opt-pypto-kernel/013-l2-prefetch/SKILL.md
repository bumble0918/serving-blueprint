---
name: 013-l2-prefetch
description: Test supported PyPTO kernel cache prefetch when a reusable weight region can be warmed before its consumer without harmful contention.
---

# Warm Reused Weights Before Their Consumer

## Use when

A later stage is reload-bound on static reusable weights, with enough independent preceding compute to hide a warm.

## Procedure

1. Verify the installed API, backend/driver and runtime transfer provider before trying the feature. Syntax accepted by a frontend or a simulator does not establish that the actual hardware performs the warm. Historical target support is evidence to recheck, not a permanent platform rule.
2. Identify a reusable GM region supported by that API and ensure the useful warm set fits the effective L2 working set alongside competing data. If the API requires flat contiguous static sources, arbitrary paged/data-dependent KV does not satisfy it.
3. Use the supported view and context lifetime. On revisions exposing the `pl.prefetch` interface, a core scope can create `ctx = pl.prefetch.make_context()` and issue `pl.prefetch.async_prefetch(flat_weight, ctx)`. Resolve its signature and target support before applying this version-dependent example.
4. Anchor the warm with a real task dependency early enough to finish before the consumer but after the last major eviction. One scope/context avoids serial repeated setup.
5. A pure cache hint writes no tensor and must not become a fake data dependency. Normal consumer correctness must hold if the warm is late or absent. Use session/wait only for a separate explicit residency requirement supported by the API.
6. Compare no warm, a bounded useful-set warm, and anchor placement in the requested operator or authorized caller. Record warm bytes, transfer span and consumer span; partial, oversized or late warms can regress.

## First experiment: test the anchor, not just the warm size

Compare a no-warm control with one whole useful-set warm, then move only the anchor earlier. Use a real producer TaskId for required ordering; do not manufacture a tensor read to pretend the hint consumes that tensor. Keep one context/scope for a related warm set and remove unrelated weights that cannot fit or arrive before use.

Measure the warm and consumer in the requested operator or authorized caller, optionally with guarded stage timing. A consumer-only replay removes the intervening eviction, so its warmed steady-state result cannot establish the original benefit. A historical load-based warm task is a different implementation from an SDMA prefetch API; neither establishes support or profitability for the other.

**Expected signal:** the warm completes in available slack and the later consumer's reload cost falls. **Counterevidence:** self-eviction, consumer contention, extra waiting, or no caller improvement. See [three distinct residency mechanisms](../references/history-lessons.md#three-distinct-residency-mechanisms).

## Correctness and validation

Keep all numerical and state checks. Include the workload that evicts the weights between iterations; a benchmark repeatedly running only the consumer can flatter cache warming. Prefetch task duration or apparent bandwidth alone is not end-to-end benefit.

## Scope and related skills

This owns asynchronous L2 residency hints, distinct from kernel load/compute buffering in 009 and cache bypass in 012. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S3 L2 prefetch guide; commits [a4d4e7ad](https://github.com/hw-native-sys/pypto-lib/commit/a4d4e7adbd3879afe525f7385e6b87b7708d63d7) and [edb2d0c9](https://github.com/hw-native-sys/pypto-lib/commit/edb2d0c9ed8f5fa8e8584bdee105354970681cdd) describe historical load-based A5 warming and a separate earlier-anchor a2a3 SDMA warm, respectively; they do not establish interchangeable platform support. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
