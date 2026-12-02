---
name: 015-numerical-equivalence
description: Remove PyPTO kernel numeric overhead only with an explicit domain proof and preserved required rounding, quantization and output boundaries.
---

# Reduce Numeric Cost with Explicit Equivalence

## Use when

Wide intermediates, repeated casts, division or software numeric sequences dominate a validated hot path.

## Procedure

1. State the unchanged public contract and input domain. Separate exact payload/scale requirements from tolerance-based floating outputs.
2. Trace every rounding boundary, including BF16 stores that disappear under fusion. Preserve those casts in registers if they are part of the computation.
3. Propose one substitution: eliminate a proven redundant conversion, narrow an exactly representable product, or replace division under a proven range/domain argument. Prove special-value and quantization-threshold behavior before relying on algebra.
4. Validate against an independent reference using the original thresholds. Include threshold-adjacent values, ties, subnormals and extreme magnitudes, not only random inputs.
5. Keep accumulation/reduction reassociation separate from elementwise equivalence. Exact products do not prove exact sums.
6. If an independent check demonstrates a reference defect, handle it as a separate correctness change applied consistently to baseline and candidate, and label the resulting common baseline. Do not count the semantic repair as an optimization or change kernel, golden and tolerance together to obtain a pass.

## First experiment: enumerate a finite conversion domain

Draw the cast graph and state each value's range and significand width. If a low-bit product is claimed exact in FP16, enumerate the supported payload/scale pairs and compare required final BF16 bits with an independent wider calculation. Keep formats with a wider exponent domain on their separately justified route.

Do not infer a generic FP16 rule from E2M1 times finite E4M3 evidence, or use a global Torch precision flag to model one local HF32 projection. Keep normalization statistics, accumulation and split-K combination at their required precision. For an arithmetic substitution, test subnormals and quantization-threshold crossings as well as ordinary finite values.

**Expected signal:** one redundant wide conversion/arithmetic sequence disappears under the same gate. **Counterevidence:** double rounding, a changed quantized payload/scale, or a locally faster instruction hidden behind unchanged memory cost. See [primitive and numeric controls](../references/history-lessons.md#primitive-and-numeric-controls).

## Shrink divide extent without assuming rounding equivalence

A candidate `(a*A + b*B)/d -> (a/d)*A + (b/d)*B` moves division from a broadcast matrix to short coefficient vectors. Count the changed dynamic operation extent, then test division-by-zero/special values where supported, overflow, cancellation, tiny denominators, rounding and downstream quantization thresholds. It changes arithmetic association; keep the original gate and the task's mathematical contract.

Diff generated PTO/native code first: a reciprocal/broadcast rewrite may already lower identically. Check orchestration and launch settings as well before concluding that the complete executable is unchanged.

Keeping a residual stream FP32 across stages is a separate numerical/interface migration, not a bit-neutral deletion of BF16 boundaries. Higher internal precision does not preserve prescribed rounding automatically. Apply only when permitted by the existing task contract, update every reader/writer and validate the complete affected caller; a historical single-run percentage does not justify promotion.

## Correctness and validation

Check intermediate and final boundaries, scale bytes, saturation, BF16 double rounding and state writes. Audit inline quantizer copies when shared helpers change. Measure the full target; a cheaper instruction may be hidden by preprocessing or memory stalls.

## Scope and related skills

This is a proof-driven candidate, not permission to lower model accuracy. Fusion uses 007 while retaining these obligations. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S1 M08, OCP migration and power-of-two controls; A2/A3 BF16/quantization cases; commits [aadd8ec1](https://github.com/hw-native-sys/pypto-lib/commit/aadd8ec12271189ac43c614941998312902afa7f) and [2af6b46b](https://github.com/hw-native-sys/pypto-lib/commit/2af6b46beb7626f990235915b9a04a421d6715cb) show precision repairs that constrain optimization. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
