---
name: 005-streaming-state
description: Reduce PyPTO kernel intermediate traffic with mathematically valid streaming sufficient statistics and bounded scratch.
---

# Stream Intermediates with Bounded State

## Use when

Large score/probability buffers dominate GM traffic or heap capacity, and the result admits a sufficient statistic.

## Procedure

1. Derive the streaming state and identity before editing. For online softmax use max m, denominator l and weighted numerator a.
2. For a tile with logits s and values V, set `m_new=max(m,max(s))`, `alpha=exp(m-m_new)`, `p=exp(s-m_new)`, then `l_new=alpha*l+sum(p)` and `a_new=alpha*a+p@V`. Final output is a/l under the original empty-row contract.
3. Handle the initial/all-masked state explicitly to avoid `-inf - -inf`. A sink/logit-only term changes the denominator but contributes no value vector.
4. Carry compact state across bounded chunks. Size scratch for live operands, pipeline copies and any partial states; compare saved traffic against extra launches and rereads.
5. If all useful data fits one tile, compare a direct reduction without recurrence overhead. Preserve the existing numerical contract rather than assuming algebraic equality implies bit equality.

## First experiment: replace one materialized chunk

Inventory a full intermediate as `queries * selected_keys * channels * element_bytes`, then choose a bounded query chunk and streaming state. Compare that allocation with the state and operands live at one time; include index and output scratch, not only the largest tensor. Retain an explicit completion before the next chunk overwrites shared storage.

If the whole valid attention window fits one tile, separately try a direct softmax plus sink instead of introducing recurrence state. Verify the location of BF16 probability rounding and all-masked behavior against the original gate; a direct formula can be mathematically equal but numerically different.

**Expected signal:** materialized GM bytes and resource pressure fall while chunk launch cost stays bounded. **Counterevidence:** extra passes, repeated loads or recurrence rounding increase caller latency/error. A bounded scratch tensor is not a bound on the full runtime arena.

See [streaming storage and single-window attention](../references/history-lessons.md#streaming-storage-and-single-window-attention).

## Check real trip counts before adding a streaming pass

Evaluate actual chunk/work-count loops for each supported history. A loop that executes once in a short case offers no repeated scan to remove; precomputing its max in another pass can increase work. If invalid partitions disappear, preserve the original required merge order or pass the unchanged numerical gate with a justified reassociation. Block-level arithmetic pruning does not automatically permit dropping the corresponding merge/control step.

## Correctness and validation

Check extreme logits, empty partitions, all masked rows, sinks, short final chunks and long histories. Keep any required BF16 narrowing before PV. For reused scratch, prove consumer-before-next-overwrite ordering and allocation retention across chunks.

## Scope and related skills

This removes full intermediates using sufficient state. Use 006 for parallel partial reductions that can still materialize bounded partials. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S1 M03 and sparse-MLA/SWA cases; A2/A3 online recurrence cases show that batching ordered updates differs from changing recurrence mathematics. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
