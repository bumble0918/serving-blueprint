# Ascend Compiler, Lowering & ABI Invariants

Verified profiling/runtime pins in historical references: PyPTO `98752784`, Simpler `c1f89ea4`. Hardware family note: Atlas A3 can report `Ascend910` with NPU Name `9392` → use `A3-ops` (vs `910b-ops` for Atlas A2).

## Compiler-vs-Hardware 4-Level Proof

Treat four claims separately: **importing** ≠ **compiling** ≠ **lowering to backend** ≠ **improving the caller**. Accepted kwargs and legacy flags (such as a disabled double-buffer flag) can be silently ignored by nested specializations or modern planners. Always inspect specialized pass/final code and real execution.

- **Persistent JIT cache vs execution**: Compile-cache hits reduce startup/build cost only — never report them as faster operator execution. Explicit diagnostic builds may bypass reuse.
- **Memory accounting**: Never sum two AIV UB budgets or combine L1 (`Mat`) + UB (`Vec`). `Left`/`Right` (L0) are compiler-managed staging, not independent DSL budgets.
- **Buffer isolation**: `pl.MemRef("name")` + `pl.Mem.Vec` creates storage identity, not a timing guarantee. Views/inplace updates must keep the source allocation's identity; aliasing a view under a new `MemRef` name lies to the compiler. Distinct names without surviving distinct addresses do not prove isolation.
- **PH001**: Compiler performance hint, **not** an illegal-access verdict.

## Scope Nesting, Ring Heap & Synchronization

- **Scope nesting rules**: `AUTO` inside `MANUAL` scope can be rejected by the compiler. Sibling scopes can share a ring, and deeper nesting can fold into one ring on some runtimes.
- **FIFO reclamation**: Closing a scope does **not** guarantee immediate FIFO reclamation; the oldest still-live allocation pins the ring. Disabling a helper's auto-scope flag alone may not change placement.
- **Hard in-kernel barrier deadlock**: Requires all participants resident simultaneously. Multiple waves entering a hard barrier **deadlock** even when total block count looks legal. Soft polling barriers require exact participant count, independently owned initialized workspace, epochs, and progress.
- **Barrier ≠ coherence**: Arrival at a barrier does **not** prove async stores finished or GM caches are coherent.
- **Device-side scalar metadata L1 D-Cache coherency**: When auto-`dcci` insertion is off and runtime early-dispatch is on, a dependency-gated consumer using scalar `pl.read` on device-written metadata (`pl.write` / `TSTORE`) can read stale L1 D-Cache values left by prior full chunks (causing out-of-bounds `TLOAD` / `NaN` on unaligned partial tail chunks). Call `pl.system.cacheinvalid()` at each consumer kernel entry (covering both AIC and AIV on mixed cores), or bulk-load via MTE2 `pl.load` then `pl.tile.read`. Reproduce quickly with full-chunk cache-pollution warmup followed by unaligned tail chunks.
- **Dynamic `valid_shape` + `pl.fillpad` order**: On-chip transforms such as `pl.tile.transpose` can reset dynamic `valid_shape` to the full physical shape, turning a following `pl.fillpad` into a no-op (often masked by reused zeroed UB). Always execute `pl.fillpad` **before** `pl.tile.transpose` on partial tail tiles.
- **Region-based cache invalidation footgun**: May invalidate only the **base cache line**, not the full tensor shape.

## Cross-Core FIFO & AIV Lane Ownership

- **`cross_core_slot(slot_num=..., local_slot_num=...)`**: Some targets reject explicit `local_slot_num`. Local capacity must cover all simultaneously live popped tiles and aliases, not just nominal pipeline depth.
- **Split direction ≠ slot depth**: An explicit 2-AIV **no-split** region executes its entire body on **each** lane — partition work with lane ID. Explicit shard/gather bridges need compatible split modes; a no-split gather is not a reduction of two distinct lane values.
- **FIFO credit hazard**: Double-counted initial FIFO credits corrupted only one panel range on historical stacks. An idle AIV lane may still owe a protocol credit; never predicate it away without proving the protocol. Balance initial credits, push/pop/release, unused startup slots, final drains, and exit ack.

## Split-K `init_cond` & Accumulator Quirk

- `matmul_acc(..., init_cond=(k==0))` inside a loop starting at zero worked in `a0d1c3e0` (a2a3 routed-expert fastest-rank median **125.1 → 120.8 µs**) but was **rejected** in `f1367920` (output-proj) with an `Acc`-address-space requirement, forcing a peeled SPMD form. Compile the exact accumulator space, op, and launch form — never universalize one kernel's lowering success.

## Physical Layout, Stride & Pitch Footguns

- **Packed UINT8 FP4**: Holds **2 nibbles per byte** — logical row width 512 = **256 carrier bytes**. Using logical nibble width for byte arithmetic addresses the wrong row.
- **Padded scale tile**: A sliced view with **16 meaningful cols** inside a padded physical row corrupts on dense reshape; compact valid columns before dense reshape unless parent stride is preserved.
- **Native partial-row tile pitch**: Enlarging an HC row tile 16 → 32 on a 72-row workload leaves the last 8 rows wrong unless **both** operand move pitch (L0A) **and** accumulator store pitch match.
- **Historical 512-byte recommendation**: **Not** a universal legality rule or NZ fractal size. GM granularity, recommended trailing width, NZ fractals, and L2 cache lines are separate quantities.

## Numeric & Primitive Quirks

- **MXFP8 / FP4 / E2M1 / E4M3 / E8M0**: Two kernels both called "MXFP8" can differ in exponent codes vs BF16 multipliers or packed pitches. Reinterpreting exponent bytes as BF16 is invalid. **E2M1 × nonnegative finite E4M3** is exact in FP16 before BF16 narrowing, but this proof does **not** generalize to **E8M0**, arbitrary BF16 multipliers, or QK/PV accumulations.
- **Native `argmax` signed-zero quirk**: Passes ordinary ties but picks **`+0.0` over an earlier `-0.0`** within a vector repeat — violating a strict first-index tie rule. Test both signed-zero orders, repeats, tails, and NaNs; adding `+0.0` does not guarantee preserving subnormal bits.
- **Unconsumed DCE probe footgun**: An unused cast/conversion eliminated by DCE or offset-0 assembly does **not** prove lowering support. Test **all 256 carrier bytes** at **nonzero row/col offsets** through **2 scratch-reuse iterations** with inactive-output canaries, then consume the output in the real compute path.
- **Scale & dtype hygiene**: Typed parent buffers cannot change dtype via a runtime branch. For independent packed groups, slice the backing group before applying group-local views. Audit inline quantizer copies after any scale-policy migration.

## Raw Native ABI & Platform Boundaries

- **Raw ABI order**: Frontend declaration order ≠ raw argument order after extending a native ABI. Descriptor/scalar mismatches compile cleanly and fail as **device timeouts**. Distinguish raw, formal, system/user workspace addresses, and owned intervals.
- **Raw metadata tails**: Reserved words that no task defines must be poisoned/guarded rather than compared to an oracle; conversely, reading only consumed public outputs can miss omitted cache/state writes.
- **Cross-platform boundary**: Never extrapolate A5 FP4/MX capability or A5 load-based SPMD warm (`a4d4e7ad`) to A2/A3, or assume `a2a3` SDMA `pl.prefetch` (`edb2d0c9`) works on A5. Check the active target and build.
- **Preferred launch spelling**: Source notes conflict on `for pl.spmd` dependency tracking; prefer the captured context-manager form `with pl.spmd(...) as done:` (or verify the installed revision's tests).
- **Signature-only specialization & MMA phase**: Final-phase stores waiting on an unproduced matmul flag are protocol errors, not proof small M is unsupported. Validate repeated calls and changed shapes.
- **Historical evidence provenance**: `6b6c85ef` (consumed native projections), `8bbc8f5c` (retained L1/native output), `aadd8ec1` / `2af6b46b` (precision/tie repairs), `18242c49` (inline payload+scale records), `54c15593` (explicit AIV shard offsets).
