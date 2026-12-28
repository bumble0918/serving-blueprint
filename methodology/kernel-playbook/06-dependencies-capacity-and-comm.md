# 06 — Dependencies, Scratch Lifetime, Capacity & Distributed Dataflow

## Dependency Graph (`AUTO` vs Explicit)

- **`AUTO` + explicit `deps` = union**: Deleting `deps=[...]` alone may leave an inferred TensorMap/creator edge intact. Opt-outs require frontend-supported `manual_dep=True`, `no_dep_args`, or `pl.no_dep` strictly on the proven disjoint/replaced access.
- **Verify edge sources after editing**: Inspect generated edges (`creator`, `tensormap`, `explicit`) and check for cycles or fallback warnings (a tool can emit invalid simplified output while exiting 0). Pass completion through inline boundaries via `TASK_ID` scalar / captured `with pl.spmd(...) as tid:`.
- **Transitive edge removal (`c80a7e32`)**: Removing redundant direct `quant → W2 activation` edges (preserving `quant → W2 → activation`) and buffer-wide scatter tracking (unique route rows + completion fan-in before combine) kept EP2 at **177 tasks** while cutting edges **727 → 695**, and reduced EP16 strict worst dependency live usage **15955/16384 → 14180/16384** (headroom **429 → 2204**) — **capacity evidence, not automatic speedup**.
- **Neutral edge-removal control (`0d39ad3c`)**: Splitting shared cache-writer joins and simplifying output chains kept correctness with **0 wall improvement** (other controls regressed).
- **Inplace writeback**: Wait for the last real reader of old bytes (often gather completion), not the entire later attention stage.

## Scratch Lifetime & Runtime Capacity Pools

- **Creator retention ≠ execution reachability**: A path through a completed writer or dummy join does **not** protect the backing allocator's lifetime. List `creator → aliases/views → all readers → owning scope close` (latest writer and creator can differ).
- **Ring-heap pinning**: Closing a child scope does **not** guarantee immediate FIFO reclamation; the oldest live allocation pins the ring, and nested scopes can fold into one ring. `AUTO` inside `MANUAL` scope can be rejected (`22304906` localized GLM sublayer/layer scopes and bounded launch fields).
- **Slab removal (`52cd064c`)**: Tile-local routed scratch + direct scatter (no full `recv_y`) removed **~256 MiB** slab at EP16 — capacity gain, not an established latency speedup.
- **Measure one pool before resizing**: Track per-ring GM heap, task slots, dependency entries, TensorMap metadata, launch-field widths, and DFX overhead separately (a workload can pass normal execution while DFX exhausts a different pool).
- **Monotonic ring-counter formulas** (after verifying schema/units and wraparound):
  ```text
  scope allocation throughput = end.head - begin.head
  exit occupancy              = end.head - end.tail
  scope pressure upper bound  = end.head - begin.tail  # includes entry backlog; can exceed capacity
  ```
- **Failure hygiene**: An allocator no-progress timeout is not proof of permanent deadlock; inspect FIFO head progress, do not enlarge all rings blindly, and never replay partially mutated failed state unchanged.

## Distributed Dataflow & `defer_wait` Protocol

- **Batch & pack (`b7c33c2f`, `c223be46`)**: Batch contiguous remote stores/metadata by destination, pack payload + scales into row packets, and balance communication workers by **routed row counts** (not just expert counts). Anchor `notify` to the real payload producer (`b1f4838c`); a `notify` alone does not prove non-draining stores are globally visible.
- **Core-holding wait cycle proof**: Before using `defer_wait`, verify: (1) reachability & scratch retention are valid, (2) the missing publish block never ran, (3) compatible cores are held by waits blocking peer progress, and (4) resource pools are not exhausted.
- **3-task `defer_wait` split**:
  1. `publish + notify` task
  2. **Registration-only `defer_wait` task** — returns control immediately and does **NOT** resume its body after readiness
  3. `finalize` task depending on both local publication and wait completion (holds all post-condition compute/consumption).
- **Empty-owner / zero-token ranks**: Must **still participate** in collective/epoch protocols even when local arithmetic is empty.
- **Epoch freshness**: Fused per-row publication counters must carry expected **epoch** identity (or proved reset/retirement) so a fast rank's next-epoch store cannot satisfy a slow rank's current wait. Test skewed routing and wrapped epochs; report synchronized cross-rank latency, not fastest-rank alone.
