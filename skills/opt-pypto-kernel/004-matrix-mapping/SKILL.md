---
name: 004-matrix-mapping
description: Map related PyPTO kernel dot products or weighted sums to useful Cube matrix tiles when operand reuse can amortize packing and setup.
---

# Map Repeated Dot Products to Cube Work

## Use when

Vector loops compute many related dot products sharing operands, while Cube capacity is available.

## Procedure

1. Derive matrix axes from the original formula: group independent queries, heads, tokens or outputs along M/N and retain the true reduction along K.
2. Select input, accumulation and output dtypes explicitly. Include pack/transpose, minimum tile padding and result conversion in the cost model.
3. Populate padded rows with the appropriate identity and use real independent work in those rows where possible; replicating one head into all rows wastes arithmetic.
4. Implement the smallest matrix-shaped candidate. Inspect generated PTO/native code to confirm that the expected Cube instruction path executes.
5. Tune useful row occupancy and compare the complete vector and Cube routes, especially at batch one where setup can dominate. Apply 008 only after matrix mapping is established.

## First experiment: derive the matrix axes

For scores `score[q,n] = sum_h(c[q,h] * relu(dot(Q[q,h,:], K[n,:])))`, form QK rows from independent `(q,h)` pairs and candidate columns n. The weighted head reduction can be another matrix operation using query-isolated block-diagonal coefficients. Do not combine different queries' coefficients across the diagonal.

Start with QK mapping while preserving the baseline postprocessing. Moving ReLU/dequantization/reduction to Cube/FIXPIPE is a separate trial because it can introduce intermediate rounding and scaling. Include odd-query fallback, valid-candidate masks, coefficient storage and conversion costs.

**Expected signal:** intended Cube instructions execute and total stage/caller time drops. **Counterevidence:** padding, coefficient setup, lost Vector overlap or changed score/TopK acceptance. A historical patch that changed a numerical gate is design evidence, not a controlled speedup under your unchanged gate.

See [matrix scoring and its numerical boundary](../references/history-lessons.md#matrix-scoring-and-its-numerical-boundary).

## Correctness and validation

Check transpose direction, head/row indexing, reduction order, accumulation error and all output owners. Matrix mapping is unsuitable if padding, packing or changed rounding costs outweigh throughput. Fewer arithmetic operations in an alternative algorithm do not alone imply lower time.

## Scope and related skills

This changes the arithmetic mapping. Worker count belongs to 002 and buffer-constrained tile selection to 008. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S1 M02 and the A2/A3 real-head tiling case; commit [ea95a4aa](https://github.com/hw-native-sys/pypto-lib/commit/ea95a4aa6e11a976755e85f7ec7cc982e6e3a6c7) vectorizes related projection work and is a comparison point for engine placement. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
