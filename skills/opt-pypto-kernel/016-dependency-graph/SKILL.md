---
name: 016-dependency-graph
description: Improve PyPTO kernel readiness by refining proven redundant dependencies while retaining semantic ordering and completion.
---

# Refine Dependencies Without Losing Ordering

## Use when

False buffer-wide edges serialize independent work, dependency metadata is large, or an inplace update races a real reader.

## Procedure

1. Inspect the actual compiler/runtime dependency graph, names and generated orchestration for the exact task occurrences. Locate these artifacts from the current invocation rather than requiring a particular filename or directory. Establish whether producer and consumer exist, and whether a direct/transitive path exists.
2. For each accessed allocation/view, classify RAW, WAR, WAW and control-only ordering. Do not assume automatic tracking supplies reader-to-overwriter WAR for every input mode.
3. Remove an edge only with a proof of disjoint addresses or an alternative mandatory path on every relevant branch. AUTO and explicit dependencies are a union; deleting `deps=` alone may leave an inferred edge.
4. Use only dependency opt-outs supported by the installed frontend, such as `manual_dep=True`, `no_dep_args` or `pl.no_dep`, on the narrow access covered by the proven replacement contract. Verify whether the exact launch form accepts dependencies and exports a TaskId; on supporting versions a captured `with pl.spmd(...) as tid` form supplies that handle. Do not infer another version's launch semantics from spelling alone.
5. Use explicit TaskId dependencies for side effects, WAR, communication and cross-epoch handoff. Pass completion through inline boundaries using the supported TASK_ID scalar form; join multiple real producers with one no-work fan-in when needed.
6. For inplace cache writeback, wait for the last real reader of old bytes, often gather completion, rather than the full later attention result. Include current-token overlays and persistent-state visibility.
7. Reinspect the generated graph after editing and compare caller latency and dependency live peaks separately.

## First experiment: remove one transitive edge

For a mandatory chain `quant -> W2 -> activation`, check whether the direct `quant -> activation` edge is redundant on every dynamic branch. Remove only that direct edge, regenerate dependencies and prove activation still waits through W2. Distinguish fewer edges from fewer tasks and from a latency gain.

For a buffer-wide false scatter edge, prove disjoint route rows in the same epoch and retain a completion fan-in over every real scatter before combine. A narrow `no_dep_args` may suppress automatic tracking, but it does not manufacture missing completion or allocator retention.

**Expected signal:** fewer generated redundant edges or earlier legitimate readiness while mandatory paths remain. **Counterevidence:** optional middle tasks, missing zero-token handoff, retained AUTO edges, or lost creator references. See [dependency and live-set controls](../references/history-lessons.md#dependency-and-live-set-controls).

## Replace an overbroad readiness join with exact writers

If RAW gather needs only the RAW cache writer and compressed gather only the compressed writer, compare replacing their shared dummy fan-in with the corresponding writer TaskIds. Preserve any public completion that must still join both, allocation creator retention, and paths for optional/empty branches. Removing a join is not permission to read the other buffer early.

After editing, compare the actual generated edge set and edge sources. A TensorMap/creator edge may keep the same predecessor pair after explicit `deps` removal. Then an earlier-readiness claim is unsupported; any metadata or scheduling effect needs separate evidence. Even a cleaner graph with fewer real edges can be wall-neutral or slower, so report reachability/resource results separately from a speedup.

## Correctness and validation

Prove reachability through empty-owner, optional-compute, zero-token and later-epoch paths. Retaining task order does not prove allocation lifetime; use 018. An observed timeout with an ordered graph can be a resource cycle; use 020 rather than adding arbitrary barriers.

## Scope and related skills

This owns semantic graph edges. Early staging leaves these edges intact (017); allocator creator retention is separate (018). Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S2 dependency-liveness; S3 scheduling guide; S1 A2/A3 inplace/edge cases; commits [89f27724](https://github.com/hw-native-sys/pypto-lib/commit/89f2772415a3a346975c74f9a1227c0fa3178c4d) and [b1f4838c](https://github.com/hw-native-sys/pypto-lib/commit/b1f4838c6450f950f9f2e20d134d8afef96b027b). See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
