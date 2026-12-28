# 04 — Matrix Tiles, Pipeline Buffering, Vector Lanes & Physical Layout

## Cube Mapping & Tile Budgeting

- **Axes & numeric caveat (`81d336f2`)**: Map related dot products `(q, h) × n` to Cube with query-isolated block-diagonal head coefficients (odd-S fallback). Moving INT32 QK → FP16 intermediate (ReLU + fixed scale) → FP32 reduction changed the score acceptance gate to **0.5% outliers** — design evidence only, not a speedup under an unchanged gate.
- **Memory & compiler checks**:
  - `Acc = M * N * acc_bytes * live_accumulators`; include operand buffers (`M*K`, `N*K`), softmax/epilogue scratch, padding, and pipeline copies.
  - Plain `matmul` may compiler-subtile with extra FIXPIPE drains; `matmul_acc` / on-chip consumers are stricter.
  - `Left`/`Right` (L0) are compiler-managed staging, not DSL budgets; never sum two AIV UB budgets or combine L1 (`Mat`) + UB (`Vec`).
  - **`PH001`** is a performance hint, **not** an illegal-access verdict.
- **Load panel ≠ compute fragment (`31ed39ac`)**: Larger load panels with smaller compute fragments, deeper pipelines, and corrected parent strides improved standalone a2a3 O-A/O-B **CAModel medians only**; full-prefill device wall was unmeasured.
- **Compact native projections (`8bbc8f5c`, `ea95a4aa`)**: Compare Cube mapping vs compensated vector-row-dot on the target; padding/setup can make Cube lose at batch 1.

## Pipeline Buffering & Reuse Events

- **Verify lowering**: `pl.pipeline(..., stage=2)` is not proof of replication/overlap — verify buffer copies, first-K load placement, trip counts, and actual hardware trace. Note: `matmul_acc(..., init_cond=(k==0))` worked in `a0d1c3e0` but failed in `f1367920` (see [ascend-compiler-and-abi.md](../hardware-invariants/ascend-compiler-and-abi.md)).
- **Paired L1/L0B/L0C reuse events (`873aad6f`)**: Replacing per-panel all-pipe barriers with paired L1 (overwrite after transfer), L0B (overwrite after Cube), and L0C/Acc (reuse after drain) events — combined with hoisted visible lengths and independent histogram accumulators — cut Ascend950DT score-select medians **293.75 → 240.25 µs** (B12/H128K) and **5633.22 → 2837.92 µs** (B80/H512K) (100 rounds/10 warmups, correctness-repaired baseline). Always drain outstanding events at loop exit.
- **Delayed consumer Mat ring (`98b21ac6`, `2257c821`)**: Retaining 3 BF16 Mat slots for PV lagging QK by 2 ticks (`lag + 1` rule: `tick 0..4` writes `0,1,2,0,1`, reads `-,-,0,1,2`) grew Mat **208 → 464 KiB** and improved TP1/B16/S8 128K profiling-off median **736.16 → 710.68 µs** (8K flat; **TP4 stayed on original path**; prototype timings predated final helper specialization). `2257c821` similarly retained RAW KV in 3 L1 slots and split shared cache-writer joins.
- **One-slot softmax double-push failure**: Pushing the same one-slot softmax payload twice for two consumers without independent ownership **failed on A2/A3**.
- **Shared MTE2 → MTE1 serialization**: One shared MTE2→MTE1 event can serialize load/PV overlap even when buffers look separate; removing a required event creates a race, not overlap.
- **Prefill tile pipeline caveat**: Pure-prefill wins can vanish on short tails or mixed batches; recheck live buffers, spilling, and downstream decode state consumption.

## Vector Lane Mapping (AIV)

- **Explicit ownership**: Write the global interval owned by `(logical_block, aiv_lane)` (e.g., `lane * (C / 2) + j` for 2-lane shard) with matching scale groups, local extents, and odd-width remainders. Nonzero Vector cycles on both lanes can be duplicated setup — inspect instruction traces per lane.
- **Two-AIV lane credit rule**: An idle lane with zero arithmetic may still owe a **FIFO protocol credit**; never predicate it away without proving the protocol. In a manual no-split 2-AIV region, the body runs on each lane.
- **Batching**: Prefer contiguous register/vector fragments (`a1c2648f`) and disjoint lane-local offsets (`54c15593`).

## Physical Layout & Strides

- **Byte-level map first**: Track logical axes, backing layout, packed element width, stride units, scale placement, and alignment. Trace a **nonzero** row/col slice byte-for-byte.
- **NZ weights & inline cache records (`18242c49`)**: Repack actual fixture/checkpoint bytes for NZ (never change annotation alone). Inline payload+factor cache rows require producer, gather, TP, prefill, decode, and golden agreement (some compressed publication costs rise).
- **Critical layout footguns** (details in [ascend-compiler-and-abi.md](../hardware-invariants/ascend-compiler-and-abi.md)): packed UINT8 FP4 = **2 nibbles/byte** (512 logical = **256 carrier bytes**); padded **16-col** scale tile corrupts on dense reshape; native HC row tile 16→32 (72 rows) needs matching operand **and** accumulator pitches; historical **512 B** recommendation ≠ legality rule or NZ fractal size.
- **GM mailbox**: Separate Cube/Vector tasks may require a GM mailbox unless a supported direct MIX/C2V/V2C channel replaces visibility, ownership, and completion. Track **dynamic** load/store ledgers, not just static load-site counts.
