---
name: 023-resident-inputs
description: Reduce repeated input-transfer cost for a PyPTO operator when preparation or invocation latency is within the requested metric.
---

# Keep Stable Inputs Device Resident

## Use when

The requested PyPTO operator repeatedly uploads unchanged weights or other stable inputs, and preparation/invocation latency is explicitly part of its target metric. If acceptance measures only device execution, use this as a separately labeled invocation diagnostic; do not claim a kernel speedup or change the timed boundary.

## Procedure

1. Identify argument bytes, copy frequency, ownership and update contract. Separate immutable weights, dynamic inputs, metadata and mutable KV/recurrent state.
2. Resolve the target framework/runtime's supported persistent allocation and invocation binding. Choose the actual consuming device and rank shard. A logical rank is not an assumed physical device number; equal world size does not establish equal shard contents.
3. Allocate/upload once for the intended session and bind the owned handle on later calls. This is an adapter to the target's existing runtime, not a requirement for a particular tensor-spec class or runner API.
4. Define invalidation for changed weights, source model/version, layout, shape, device and shard mapping. Keep cleanup valid on normal/failing completion and while asynchronous consumers remain live.
5. Verify that hidden preparation, sentinel initialization or output refresh does not recopy inputs or change cache state. Check actual call arguments, not only a persistence flag.
6. Measure initial preparation/upload, steady-state binding/H2D, device work and requested full-call time separately. Include the cold cost where the contract requires it.
7. Validate repeated changed-input calls, rank-local values, independent outputs/state and session cleanup. Mutable resident state needs its own reset/advance/readback contract.

## First experiment

Hold operator binaries and weight bytes fixed. Compare original refresh, persistent-input binding, then original refresh again on the same prepared runtime. Record the initial upload, later transfer records, first/final outputs and raw samples. A benefit in host binding or launch skew can coexist with identical kernel execution time.

**Expected signal:** repeated H2D disappears under the same public contract. **Counterevidence:** stale weights after updates, incorrect rank replicas, hidden refresh copies, changed recurrent state semantics or only a device-only metric being reported.

## Correctness and validation

The runtime/communication session can be persistent while tensors still refresh each call. Device-resident GM storage can still miss L2, use bypass and be evicted from L1/UB. These are separate lifetimes. A new call after an incompatible shape or model change must receive correct storage and bytes. Preserve output/state readback used by the original validation.

## Scope and related skills

003 shares computation, 012/013 change L2 behavior and 018 protects temporary allocation retention. This skill changes input transfer lifetime across host calls. Use [measurement.md](../references/measurement.md) and [the index](../index.md).

## Evidence

[The residency cases](../references/history-lessons.md#three-distinct-residency-mechanisms) distinguish repeated binding/H2D savings from device arithmetic improvement. Public historical provenance is optional; no source checkout is required.
