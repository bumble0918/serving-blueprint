# 02 — Task Granularity, Scheduling & Active-Work Pruning

## `pl.spmd` & Bounded Pools

- **`pl.spmd(N)` semantics**: One scheduling group of `N` logical blocks — **not** `N` independent producer completions. A single large SPMD producer delays every downstream chunk until all producer blocks finish.
- **Bounded pool template**:
  ```python
  workers = pl.max(1, pl.min(item_count, worker_cap))
  with pl.spmd(workers, name_hint="bounded_stage") as done:
      worker = pl.tile.get_block_idx()
      for item in pl.range(worker, item_count, workers):
          ...
  ```
- **Cohort split (`f1367920`)**: Splitting an output-projection SPMD group at residual-cast slice boundaries lets each slice proceed after its own writers finish (measured with cache bypass: single-card B16 single-layer median **819.60 → 787.65 µs**, 100 rounds/5 warmups; excludes serving/LM head).
- **`sync_start=True` trade-off (`df9f4d30`)**: Capping cooperating HCA/CSA cohorts to available clusters with `sync_start=True` and striding by the launched width on a2a3 B16/TP1/128K HCA **improved mean 713.1 → 700.9 µs** and cut **slow rounds (>747 µs) 103/300 → 0/300**, while **median worsened 688.0 → 699.5 µs**. Always declare mean/tail vs median before choosing synchronized admission.
- **Finite-core launch order (`5922ad68`)**: Ordering large Cube launches ahead of resource-squatting siblings can improve a critical MIX wave; prove which compatible cores are occupied before adding a fence.
- **Weight-panel token grouping (`22263deb`)**: Grouping token tiles around one shared weight panel requires homogeneous positions/lengths or per-row metadata; 4-tile grouping was neutral and lengthened static CPM.

## L2 Program-Submission Composition

Distinct from device task granularity and from GM input residency ([03](03-reuse-fusion-and-residency.md)):
- **`fd91568d`**: Composing MTP main/verify/draft from **3 → 2 L2 submissions** reduced critical-rank host decode **45.159 → 42.980 ms** (historical a2a3 8-rank profile).
- **`6f9896f7`**: Composing **2 → 1 L2 submission** showed **no material steady-state device/E2E speedup** (source explicitly notes no new NPU replay after path-only rebase). Keep standalone JIT wrappers and intermediate ownership intact.

## Early Dispatch (`allow_early_resolve`)

- **Eligibility rule**: On the inspected runtime, **ALL direct non-allocation producers** of a consumer must have `allow_early_resolve=True`. One unflagged producer (e.g., introduced by fusion) blocks early staging.
- **Policy ≠ proof**: Verify `consumer_dispatch + tolerance < max(predecessor FIN)` (2-clock-tick tolerance) with complete physical rows and PMU OFF (PMU disables speculative staging on some revisions). Report none / partial `N/M` / full `N/N` staging separately from wall latency.
- **Noise-floor control (`b1f5152b`)**: Early-resolve with retained explicit dependency moved a2a3 TP4 fastest-rank median ~**1.42%** vs ~**1.37%** baseline drift — tentative signal, not a guaranteed win.

## Active-Work Pruning & Shape Guards

- **Active-row pruning (`42516bdf`)**: Derive live token count from the final request offset, run expensive QKV projection only on active rows, and use a **separate bounded zeroing route** for inactive rows (preserving public zeros/sentinels). Audit downstream consumers that still index old allocated capacity (long prefill→decode can expose out-of-bounds writes missed by small short smoke tests).
- **Identity-gather guard**: Endpoints alone do **not** prove a contiguous interior — verify every index, owner, length, and position before bypassing gather/selection.
- **Dead zero-fill removal**: Remove initialization only after proving every byte is overwritten before every read on every eligible branch (tails, scale padding, atomic accumulators, empty experts, and public zeros may still need clearing). Poison storage and transition fast ↔ fallback ↔ fast inside one reused runtime.
- **Predication**: Order the gate writer before launch evaluation; skipping physical work must still preserve logical completion/fan-in and zero-token collective participation.
- **Shape-aware dispatch caveat**: Splitting load ranges while testing task grouping confounds attribution, and independent-op speedups can still regress full-graph stages via dependency/contention changes. Test `active = 0 / 1 / capacity`, boundary ±1, and mixed occupancy.
