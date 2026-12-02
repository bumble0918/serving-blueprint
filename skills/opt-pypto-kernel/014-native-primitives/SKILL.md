---
name: 014-native-primitives
description: Expose supported hardware primitives through PyPTO kernel lowering to replace costly software conversions or scalar work under the same contract.
---

# Expose Supported Hardware Primitives

## Use when

Generated code contains costly software format conversion or scalarized work that the target may implement directly.

## Procedure

1. Identify the expensive sequence and the exact mathematical/byte contract: format, saturation, rounding, scale grouping and special values.
2. Check the selected PyPTO/PTOAS/backend implementation and verifier for a direct primitive. Prefer a supported PyPTO expression that lowers to the primitive. A native probe can explain a gap; an extern production path is eligible only when the task permits that implementation. A pure PyPTO requirement still applies to every delivered fast path.
3. Build a small consumed-output probe using real layouts, offsets and dtypes. An IR parser accepting an op or an unconsumed conversion being eliminated is not proof of support.
4. Validate exact elementwise conversion where required, then inspect generated instructions and both lane branches. Keep matrix accumulation correctness separate from conversion correctness.
5. Integrate at the measured bottleneck and include packing, extra copies, synchronization and compile/resource costs. Compare the whole operator before promoting the route.
6. Record any capability failure as construct + revisions + error stage + minimal reproducer + recheck trigger. Revisit it when the relevant lowering or ISA support changes.

## First experiment: consume the exact primitive output

For packed conversion, test all byte patterns and compare output bits at nonzero row/column offsets, through two scratch-reuse iterations, with inactive-output canaries. Then consume the result in the intended compute path. Offset-zero assembly or an unused cast removed by DCE cannot establish integration support.

For native argmax, compare the caller's tie contract rather than only maximum values: ordinary equal numbers, both signed-zero orders, repeats, tails and required NaN behavior. A native instruction can implement a different valid hardware contract from the model's first-index rule.

**Expected signal:** generated native instructions replace the software sequence and measured integrated work improves. **Counterevidence:** an unconsumed probe, wrong stride units, missing lane branch or semantic mismatch. See [primitive and numeric controls](../references/history-lessons.md#primitive-and-numeric-controls).

## Correctness and validation

Cover finite extrema, subnormals, zero signs where meaningful, tie values and required NaN/Inf behavior. Never treat A5 FP4/MX capability as A2/A3 evidence. A native path can be correct and locally faster while providing no integrated gain.

## Scope and related skills

This changes the primitive implementing an operation. Precision changes require 015 and layout changes require 011. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S1 M06 and consumed FP4 alias/gather rechecks; commits [6b6c85ef](https://github.com/hw-native-sys/pypto-lib/commit/6b6c85ef9cc2541763f765d91cb5e2b098b4c68d) and [8bbc8f5c](https://github.com/hw-native-sys/pypto-lib/commit/8bbc8f5ca6ac3fd72f9004f509099083d5be10c3) are version-specific native projection examples. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
