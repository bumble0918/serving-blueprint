---
name: 006-reduction-decomposition
description: Shorten PyPTO kernel reductions using axis mapping, independent accumulators or valid partial-state merges under the original numerical contract.
---

# Decompose and Vectorize Reductions

## Use when

Normalization, amax, histograms, softmax or statistics spend time in a serial chain or strided vector work.

## Procedure

1. Identify the reduction axis, physical stride, output ownership and identity for empty inputs. Inspect generated vector instructions to distinguish scalarized access from a dependency chain.
2. Try contiguous vector blocks or several independent accumulators within a worker before adding tasks. Merge partials once after the loop.
3. For a long cross-worker reduction, allocate bounded private partial states and one merge stage; include its dispatch and traffic cost.
4. Use a valid merge algebra: sums/amax need their original special-value policy; softmax partials must rescale to a common maximum before merging numerators and denominators.
5. Separate reduction fragment size from Cube tile size. Compare a small direct route against split/merge for short inputs, and keep both only with a measured selection rule.

## First experiment: independent accumulators before extra tasks

For a long additive loop, distribute consecutive contributions among a small number of accumulators, then merge once. For floating point, this changes association: check the original accuracy gate and cancellation-heavy inputs. For integer histograms, prove each partial and merged bin fits its accumulator width before the change.

For softmax partials `(m_i, l_i, a_i)`, merge with `m=max_i(m_i)`, `l=sum_i(exp(m_i-m)*l_i)` and `a=sum_i(exp(m_i-m)*a_i)`, with explicit empty identities. A plain sum of independently normalized outputs is wrong. Retain a short direct route when merge overhead exceeds saved work.

**Expected signal:** the dependent Vector instruction chain shortens; a split route also needs a lower total including merge. **Counterevidence:** register/UB growth, histogram overflow, changed tie selection or dispatch cost. See [pipeline and reduction events](../references/history-lessons.md#pipeline-and-reduction-events).

## Correctness and validation

Test empty and singleton partitions, non-divisible axes, large magnitudes, NaNs/Infs where supported, and order-sensitive cases. Integer histograms require sufficient accumulator width and exact counts. Reassociation needs the existing numerical acceptance; do not relax it as part of the performance trial.

## Scope and related skills

Generic reduction mechanics live here. Exact score/index selection and tie ordering belong to 021. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S1 M10; commit [873aad6f](https://github.com/hw-native-sys/pypto-lib/commit/873aad6fe650e4c6fdefd117361d770616479799) uses independent histogram accumulators while preserving TopK order. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
