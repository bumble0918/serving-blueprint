---
name: 020-distributed-dataflow
description: Optimize communication inside a distributed PyPTO operator through batched transfers, bounded workers and correctly ordered publication and waits.
---

# Batch Communication and Keep Waits from Holding Cores

## Use when

The requested PyPTO operator is distributed and communication dominates, metadata stores are fragmented, or a wait occupies cores needed by a publisher. Skip this skill for a single-device operator without that protocol.

## Procedure

1. Map per-rank payload, metadata, notify, wait, reduce and completion. Establish peer/epoch ownership and real per-rank token distributions.
2. Batch contiguous remote stores and metadata by destination, pack compatible payload/scales, and reuse decoded scales. Bound communication workers by useful rows and target AIV capacity; balance routed row counts rather than just experts.
3. Preserve the transport's payload-before-notify visibility contract. A notify alone does not prove non-draining stores are globally visible.
4. Run independent peer waits and join publication plus waits before consuming remote bytes. Avoid serializing independent peers or whole layers without a semantic need.
5. For a stall, first prove producer/consumer reachability and scratch retention. A core-holding wait cycle requires evidence that the missing publish block never ran, compatible cores are held by waits, peer progress depends on it, and resource pools are not exhausted.
6. If supported and justified, split into publish+notify, a registration-only deferred-wait task through the installed distributed API, and a finalize task depending on both. Deferred wait does not resume its body; move all post-condition work into finalize.
7. Keep collective participants on zero-token/empty-owner ranks. Compare repeated epoch completion, routed values and real per-round cross-rank latency.

## First experiment: preserve the publication contract while batching

Choose one destination packet containing payload plus required scale/route metadata, and batch its stores without changing routing order. Anchor notify to completion of the actual payload producer. A consumer that needs local publication and remote arrival must join both TaskIds before reading the receive buffer.

For a proved wait/core cycle, put only deferred-wait registration in the wait task; all work after the condition belongs in a separate finalize task. Keep zero-token peers' protocol participation. Compare balanced and skewed route distributions because batching can shift the slowest rank.

**Expected signal:** fewer fragmented stores/metadata loads or released core occupancy while a wait remains unresolved. **Counterevidence:** a peer sees notification before payload visibility, a later epoch overwrites a window, or only fastest-rank timing improves while the synchronized step worsens. See [communication and wait ownership](../references/history-lessons.md#communication-and-wait-ownership).

## Give per-row publication a freshness contract

A fused publication counter must identify the expected epoch, or use an equivalent proved reset/retirement protocol. With overlapping calls, a faster rank's next-epoch store/notify must not satisfy a slower rank's current wait. Prove window reuse, producer visibility, expected arrival counts, reset ordering and counter wraparound; test intentionally skewed ranks across repeated calls.

Moving publication into the producer can remove a handoff while retaining a real remote transfer. Call it zero-copy only if the actual payload path proves it. Compare collective/publication fusion independently from worker/dependency changes when attributing the gain.

## Correctness and validation

Check skewed routing, empty peers, wrapped epochs, accumulation order, inactive zeros, payload visibility and notification counts. Fastest-rank medians are diagnostics; cross-rank start skew can confound causal attribution. A liveness repair is not automatically a speedup.

## Scope and related skills

This owns communication protocols and wait-resource cycles. Generic worker assignment is 002, graph edges 016 and allocation retention 018. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S2 dependency-liveness wait split; S1 distributed cases; commits [b7c33c2f](https://github.com/hw-native-sys/pypto-lib/commit/b7c33c2f2afe486e102758d2bd8cfd260fb8cdcf), [c223be46](https://github.com/hw-native-sys/pypto-lib/commit/c223be46b30a0c3aeec53aec1e87d21b6d02754f) and [b1f4838c](https://github.com/hw-native-sys/pypto-lib/commit/b1f4838c6450f950f9f2e20d134d8afef96b027b). See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
