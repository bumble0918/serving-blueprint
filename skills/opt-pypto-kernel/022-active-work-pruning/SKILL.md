---
name: 022-active-work-pruning
description: Skip inactive PyPTO kernel work with proved valid extents or predicates while preserving output, state and completion contracts.
---

# Compute Only Active Work with Measured Shape Guards

## Use when

Allocated capacity greatly exceeds active rows, ragged sparse blocks are mostly invalid, or one route regresses a distinct size regime.

## Procedure

1. Identify authoritative device/host occupancy metadata such as final request offsets, visible lengths or valid sparse-block counts. Do not infer active work from capacity or a synthetic profiling default.
2. Bound arithmetic and gather work by active rows/pages. Use masks or dedicated tail paths for partial tiles; preserve public padded-zero, sentinel or unchanged-state requirements explicitly.
3. Add a cheap initialization route for inactive output bytes if the contract requires them. Skipping compute must not expose stale scratch contents.
4. Size worker pools from remaining work and preserve launch-limit constraints. Keep mandatory distributed notify/wait/epoch work even when local arithmetic is empty.
5. If a distinct small/large algorithm wins, express a guard using actual metadata and resource assumptions. Retain a general fallback; test both sides of every threshold and transitions in a reused runtime.
6. Compare total work removed against added predicates, initialization and scheduling. A tiny case can regress even when long ragged workloads improve.

## First experiment: separate active arithmetic from inactive publication

Read the authoritative final request offset or valid-page count once at the supported orchestration/control boundary. Dispatch expensive math only for that active extent, then explicitly clear or preserve inactive public bytes according to the contract. Use poison from the previous invocation to expose stale-output bugs.

An identity gather/selection route needs the full semantic guard: all selected indices, ownership, positions, lengths and required publication must match. Checking only endpoints or an allocated shape is insufficient. Keep the general route when the guard is false, and validate boundary transitions in one reused runtime.

**Expected signal:** useful-work counts track actual occupancy instead of capacity, while inactive bytes/state remain correct. **Counterevidence:** initialization/predicate overhead dominates a small case or a zero-token rank stops participating in communication. See [active work and guard controls](../references/history-lessons.md#active-work-and-guard-controls).

## Remove a zero fill only after proving complete overwrite

Count useful versus processed rows/slots separately for short, long and mixed inputs. If the fast path overwrites a buffer completely, move its initialization to fallback branches only after proving every read follows a covering write on every eligible route. Partial tails, scale padding, atomic accumulation destinations, empty experts and public inactive zeros can still need initialization.

Poison the storage and transition from fast to fallback and back within one reused runtime. Do not omit a merge/control step merely because its arithmetic input is invalid: altered merge order, output initialization or epoch progress can change results. Measure the guard/initialization cost as well as the removed work.

## Predicate physical work while preserving logical completion

If the installed launch form supports predication, order the gate writer before evaluation and confirm the permitted expression syntax. False must skip physical computation while still satisfying required logical completion/fan-in bookkeeping. Test true/false transitions and empty-owner protocol work; a stale gate or an absent required join can make a seemingly correct pruning nondeterministic.

## Correctness and validation

Cover active=0/1/capacity, capacity tails, mixed lengths, page/tile boundary ±1 and repeated calls that decrease then increase occupancy. Preserve reduction order and BF16 boundaries for active rows. Measure caller latency on the full supported shape matrix.

## Scope and related skills

This removes semantically inactive arithmetic. Redistributing unchanged work belongs to 002; score-selection specializations belong to 021. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S1 A2/A3 ragged pruning cases; commits [42516bdf](https://github.com/hw-native-sys/pypto-lib/commit/42516bdf4d14fe5244869783a9f5664568803f50) skips padded QKV rows with explicit inactive clearing; [79be1fd0](https://github.com/hw-native-sys/pypto-lib/commit/79be1fd05d545ac366d758750d2be3650848cf5f) specializes small-token scheduling. See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
