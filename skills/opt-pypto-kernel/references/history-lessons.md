# Historical Lessons and Controlled Experiments

These are distilled cases, not additional skills or newly rerun benchmarks. Procedures and correctness obligations are included here so the collection does not depend on the original notes or any workstation directory. Public links identify source revisions where available. An implementation idea can be reusable even when the original result was combined, noisy, capacity-only or negative.

## Bounded scheduling and synchronized starts

**Skills:** 002, 001. **Decision:** preserve useful work while reducing dispatch or long worker tails; choose synchronized admission separately from pool size.

Commit [f1367920](https://github.com/hw-native-sys/pypto-lib/commit/f1367920c644bea1b1999b2444ed4535417ed8aa) splits a direct output-projection SPMD group at residual-cast slice boundaries. A consumer previously waited for the whole producer group even though it needed only one slice. Deriving cohort boundaries from the cast geometry lets each slice become ready after its own writers finish. The implementation guards the expansion geometry rather than hardcoding three groups for every possible shape. It was measured together with cache bypass: single-card B16 single-layer median 819.60 -> 787.65 us, 100 rounds/five warmups. This does not isolate the scheduling contribution or include serving/LM-head time.

Commit [df9f4d30](https://github.com/hw-native-sys/pypto-lib/commit/df9f4d302d70aab49977ea9e2ef67829e07528ab) caps cooperating HCA/CSA cohorts to available clusters, uses `sync_start=True`, and changes every work stride to the launched width. On its a2a3 B16/TP1/128K workload, HCA mean improves 713.1 -> 700.9 us while median worsens 688.0 -> 699.5 us. Slow rounds above 747 us fall from 103/300 to 0/300. This is a reason to declare the metric first: synchronized admission can reduce partial-wave tails while sacrificing useful overlap. It is not a default for independent work or oversized gangs.

Commit [5922ad68](https://github.com/hw-native-sys/pypto-lib/commit/5922ad68a8f766368ecfdec5f5b08880080131eb) also reports that ordering several large Cube launches and delaying resource-squatting siblings can help a critical MIX wave. More apparent concurrency is not always a better finite-core schedule. Before adding a fence, prove which compatible cores are occupied, that the data graph still exposes all legitimate work, and that the caller improves.

**Trial to transfer:** compare original scheduling, one bounded pool and only then a capacity-feasible synchronized/cohort variant. Keep arithmetic, device allocation and all output completions fixed. Report submissions, physical blocks, waves, tail, median and mean independently.

The same granularity question exists at the host-program boundary. Commit [fd91568d](https://github.com/hw-native-sys/pypto-lib/commit/fd91568d7fff6ed956978a2070529c4d6cc21a5b) reduces the MTP main/verification/draft composition from three L2 submissions to two and reports critical-rank host decode time 45.159 -> 42.980 ms for one historical a2a3 eight-rank serving profile. Commit [6f9896f7](https://github.com/hw-native-sys/pypto-lib/commit/6f9896f7dbe54f3bc64e2c0eae07100d5a52fd81) composes the remaining MTP layer into one per-rank L2 callable, but explicitly claims no material steady-state device/end-to-end speedup from its earlier profile. Fewer host submissions and faster device task execution are distinct results; preserve standalone wrappers and intermediate shape/ownership when transferring the composition.

## Sharing and bounded cache decoding

**Skills:** 003, 008, 022. **Decision:** choose the true reuse domain and include the cost of materializing a shared result.

In the supplied sparse-MLA case, 64 heads split into groups of 16 decode the same selected KV four times per query. Hoisting gather/decode before the head loop removes those repetitions only because all groups use the same selected indices, cache bytes and scales. It does not apply unchanged to heads with independent KV ownership.

Commit [7c8de1d5](https://github.com/hw-native-sys/pypto-lib/commit/7c8de1d59505e25aa1bf13b3f582aaa9ffe19f59) extends this reasoning to packed projection inputs. Its CP1 route reuses already quantized KV input payload/scales for compatible Q chunks; the CP route quantizes its local query rows once and slices both payload and packed scales. It removes a chunk-hidden copy, but also changes Q-B worker counts. A5 1024-token SWA prefill median is reported as 1332.8 -> 1165.1 us at 100 rounds/five warmups. Treat it as a combined public-entry result, not a reuse-only number.

Commit [0b128db5](https://github.com/hw-native-sys/pypto-lib/commit/0b128db5103c54e25c93111b0e64207babc3d073) decodes bounded packed caches once per invocation and gathers from the decoded cache across queries, retaining selected-only decode for large caches. Its A5 TP1 packed-prefill4096 mean changes 33847.770 -> 7893.561 us under the reported protocol. This is a crossover candidate: full-cache decode pays for unused rows and BF16 scratch, while selected-only decode can repeat work many times. Compare physical cache rows with selected demand, not only the query count.

Commit [00ae220e](https://github.com/hw-native-sys/pypto-lib/commit/00ae220ea9e4f4c41401d0d9e97dd080b3b621c3) prepares position-dependent RoPE/swap/compressed-index metadata once per attention kind and reuses it across layers of one forward. It preserves standalone preparation paths and per-layer scratch resets. Position-dependent metadata is not immutable across unrelated forwards. Its 43-layer a2a3 fastest-rank median result also includes early-resolve changes, so the metadata mechanism has no isolated causal timing here.

**Trial to transfer:** name the shared bytes and reuse key, count duplicated transforms before/after, bound live shared storage, and compare complete caller time. Separate immutable global tables, per-forward positional metadata, per-layer operands and mutable state.

Commit [1cb3e560](https://github.com/hw-native-sys/pypto-lib/commit/1cb3e560eefd9a2c18a3f8fc09643dafea723794) quantizes each new indexer-cache row once into INT8 plus its per-position FP32 dequantization scale, instead of re-quantizing the BF16 history on every score step. Its equivalence argument is row-local, position-independent quantization of the same rounded row; the payload/scale and all decode/prefill/cache consumers migrate together. The source reports removal of an O(history) pass, not a general permission to change quantization grouping or a universal end-to-end ratio. Recheck overwrite/version readiness and per-row scale invariance before reuse.

## Matrix scoring and its numerical boundary

**Skills:** 004, 006, 015. **Decision:** use matrix work where shared operands amortize setup, without changing accepted score semantics.

Commit [81d336f2](https://github.com/hw-native-sys/pypto-lib/commit/81d336f28b771886e5a68d30d83a1d799bcb7903) maps related CSA scores to Cube/FIXPIPE work. Queries' head rows share a Key panel; block-diagonal coefficients reduce heads while keeping queries independent. The patch keeps resident query/coefficient operands and uses a single-query path for odd S. ReLU and fixed scaling are applied while moving INT32 QK results into an FP16 intermediate before an FP32 reduction result.

The source reports a2a3 B16/S6/TP1 full-CSA improvements at 128K and 8K, but it also changes score acceptance to allow 0.5% outliers. Therefore it supplies an implementation design and a numerical-risk example, not a certified speedup under an unchanged original score gate. Re-derive range/scaling and pass the target's own gate before adopting it.

A later six-query design in [1f506ee8](https://github.com/hw-native-sys/pypto-lib/commit/1f506ee89e4843d6226c7f021813526f5eaf5b6c) scores one Key panel for several queries, retaining a separate root for each query and its causal bounds. Guarding its TP1/S6/long-history route and retaining the fallback are part of the algorithm. Its reported incremental cleanup timings must not be added to an earlier query-pair speedup.

**Trial to transfer:** map QK first with existing postprocessing, then isolate any Cube/FIXPIPE reduction or intermediate-dtype change. Check coefficient block isolation, odd-query tails, score accuracy and final selection before measuring the caller.

## Streaming storage and single-window attention

**Skills:** 005, 018. **Decision:** bound intermediates while preserving state algebra, numerical boundaries and overwrite ordering.

For 4096 queries, 640 selected keys, 512 channels and BF16 selected KV, the logical tensor is `4096*640*512*2 = 2.5 GiB`. Reusing storage for 512 queries reduces this one tensor to 320 MiB; its INT32 index storage is 1.25 MiB. Other outputs, temporary tensors and the runtime arena still exist. These numbers bound named intermediates, not total device memory. The next chunk must wait for the previous chunk's final reader before overwriting shared scratch.

Stable online attention carries maximum, denominator and weighted numerator. A new larger maximum rescales both old denominator and numerator. Empty/all-masked partitions require explicit identities; subtracting two negative infinities is not a valid initialization. A sink affects normalization without a value contribution.

A supplied SWA case fits the complete 128-key window into one tile and removes unnecessary recurrence state. The denominator/reciprocal remain FP32, and a changed probability-rounding location is still tested against the independent accuracy gate. A single-window specialization is useful only if the complete semantic window fits, including the sink policy and all visible current tokens.

**Trial to transfer:** compare full materialization, bounded chunks, and a direct one-tile route only where its guard holds. Report scratch, passes, rereads, launches and caller time separately. Fewer state variables do not prove equivalent rounding.

## Fusion wins and integrated reverts

**Skills:** 007, 003, 017. **Decision:** remove a boundary only when its saved traffic exceeds lost readiness/reuse and live-storage costs.

Commit [5354fd6f](https://github.com/hw-native-sys/pypto-lib/commit/5354fd6f0bc717932ae59a626dabe4071d203cda) attaches output projection/reduction to HC post, retaining rank-partial and reduced BF16 boundaries, padding and empty-input completions. It reports A5 C1A-reuse medians at decode/prefill, but also updates reference/error-budget handling. Reproduce a common unchanged contract or repair both comparison arms identically before attribution.

The opposite control matters: HC-pre fusion [77e253ea](https://github.com/hw-native-sys/pypto-lib/commit/77e253ea1e8aa14d58d9d29118a8cf205687f9ac) is reverted by [f6edcc9e](https://github.com/hw-native-sys/pypto-lib/commit/f6edcc9e3ee38de7115f90c27b6d9a1ba1c1df54) because of overall performance regression. Correctly fusing a local stage can lose at the complete entry.

In a supplied SWA follow-up, gather already finishes before the final query-RoPE output is available. Fusing gather into the query-dependent consumer delays work that was previously hidden and can lose early-staging eligibility through an additional predecessor. A smaller isolated fused-core duration does not imply a shorter full leaf.

**Trial to transfer:** list every original consumer and the fused task's predecessor union, preserve rounding/public outputs, then measure one minimal epilogue fusion. Reject a locally faster boundary that starts too late or harms another branch.

## Split-K initialization and tile resource controls

**Skills:** 008, 009. **Decision:** separate a compiler-equivalent expression cleanup from a real pipeline change.

Commit [a0d1c3e0](https://github.com/hw-native-sys/pypto-lib/commit/a0d1c3e0d2630bffdaa1f136d781a0698712867c) replaces peeled first-K matmuls with `matmul_acc(..., init_cond=(k==0))` inside a loop starting at zero. The peeled version leaves its first load outside the software pipeline; moving it into the loop can hide real work. Sites with an already folded in-loop branch are reported flat. Its a2a3 routed-expert fastest-rank median changes 125.1 -> 120.8 us; some other components remain flat and per-layer regressions exist. The 43-layer result is a separate end-to-end comparison.

Do not universalize this syntax. The later output-projection patch [f1367920](https://github.com/hw-native-sys/pypto-lib/commit/f1367920c644bea1b1999b2444ed4535417ed8aa) retains a peeled SPMD form because its exact tensor accumulator lowering is rejected with an Acc-address-space requirement. Compile the actual accumulator space, op and launch form. A historical success in one kernel is not proof for every `pl.spmd` body.

Commit [31ed39ac](https://github.com/hw-native-sys/pypto-lib/commit/31ed39ac175c453cdbfcc48bdade045797a27a64) changes prefill output projections using larger load panels, separate smaller compute fragments, deeper pipelines and correct parent strides. Reported a2a3 CAModel medians improve for the standalone O-A/O-B kernels, but full-prefill device wall time is explicitly unmeasured.

**Trial to transfer:** inspect memory report and generated first-load placement, alter one axis and check Mat/Acc/Vec. Keep load-panel size, compute fragment, depth and worker geometry as distinct knobs. Use simulator evidence to select candidates, then benchmark the original public caller.

## Pipeline and reduction events

**Skills:** 009, 006, 021. **Decision:** replace synchronization only with a complete per-resource reuse contract.

Commit [873aad6f](https://github.com/hw-native-sys/pypto-lib/commit/873aad6fe650e4c6fdefd117361d770616479799) replaces a per-panel all-pipe barrier with paired L1, L0B and L0C reuse events. L1 cannot be overwritten before its transfer, L0B cannot be overwritten before Cube consumption, and Acc cannot be reused before drain. The final loop drains outstanding events, and both AIV slot credits remain required. The same patch hoists visible lengths and uses several independent histogram accumulators.

Its Ascend950DT isolated C2 score-select medians are reported as 293.75 -> 240.25 us at B12/H128K and 5633.22 -> 2837.92 us at B80/H512K, against a correctness-repaired baseline, 100 rounds/ten warmups. Those are combined score-select results, not a barrier-only gain or a model result.

A historical A2/A3 attention control failed when the same one-slot softmax payload was pushed twice for two consumers without independent ownership. Hand capacity arithmetic did not prove the FIFO protocol. Recheck startup, two-lane credit accounting, wraparound and tails after every buffering change.

**Trial to transfer:** draw one slot's producer, consumer, acknowledgment and next overwrite. Remove one broad barrier only when all hazards have precise events; verify real overlap and repeated-call correctness before adding depth.

A concrete delayed-consumer reuse case is [98b21ac6](https://github.com/hw-native-sys/pypto-lib/commit/98b21ac63dee6a380818a2c5c98755b098fcb341): TP1 CMP QK retains three BF16 Mat tiles for PV two ticks later. Mat grows 208 -> 464 KiB in that build, while TP4 keeps its original path. The reported profiling-off TP1/B16/S8 median at 128K is 736.16 -> 710.68 us; at 8K it is effectively flat. Those timings used a prototype predating final helper specialization, which limits final-source attribution. The full methodology separately reports a slower diagnostic capture for this same optimization direction; instrumentation-mode differences must not be folded into the benchmark ratio.

Commit [2257c821](https://github.com/hw-native-sys/pypto-lib/commit/2257c8215b95cf2497ab5373c7beef30b75ce46b) similarly retains RAW KV in three L1 slots and replaces a shared cache-writer join with per-writer readiness. RAW reuse applies to several TP paths, but the reported measurements cover TP1 only. RAW reuse and the added dependency split have separate incremental comparisons. A larger retained buffer, changed graph and different profiling condition are independent factors, not additive savings.

## Physical layout, strides and lane ownership

**Skills:** 011, 010, 014. **Decision:** preserve physical pitches and storage units through every view or split.

A supplied sparse-MLA scale tile has 16 meaningful columns in a padded physical row. Treating a sliced view as dense during reshape mixes scales with padding. Compacting valid values before the dense reshape fixes that path. A first-row or offset-zero test can miss the error; the lesson is not that every reshape is broken.

Packed UINT8 FP4 has two logical values per byte. A logical nibble row width of 512 can correspond to 256 carrier bytes; using the logical stride directly for one-byte carrier arithmetic addresses the wrong row. Test nonzero rows/columns and changed shapes, not only assembly at offset zero.

A native HC case enlarges its row tile from 16 to 32 while processing a 72-row workload. The last eight rows require compatible compact operand and accumulator pitches; fixing only the L0A move still leaves a wrong accumulator block. A valid extent alone does not select the right native overload.

Commit [18242c49](https://github.com/hw-native-sys/pypto-lib/commit/18242c49379d08f57715b1006b4049ff1ef1b7db) changes window/compressed cache rows to inline payload-plus-factor records, requiring producer, gather, TP, prefill, decode and golden agreement. Its reported gains are selected kernel durations; some compressed publication costs increase. Commit [54c15593](https://github.com/hw-native-sys/pypto-lib/commit/54c155933616276495f50104ff72fb79c224d45d) illustrates the related ownership requirement for lane-local W2/scales: disjoint AIV shards need matching local offsets and partial-token handling.

**Trial to transfer:** trace one nonzero offset byte-for-byte, verify exact payload/scale outputs and canaries, then compare traffic/time. For NZ and bypass use independent controls; do not attribute their combination to a layout label.

## Primitive and numeric controls

**Skills:** 014, 015. **Decision:** prove both supported lowering and the exact required numerical domain.

A supplied consumed-alias recheck uses a UINT8 tile aliased as packed FP4, converts to BF16 and consumes the output. It tests all 256 carrier bytes, signed zero, nonzero offsets, two scratch-reuse iterations and inactive canaries. That retires one previously failing conversion path on those pins, not every packed view or gather restriction. Native conversion can win where a lookup-table decoder is correct but neutral at the complete operator.

For E2M1 values times nonnegative finite E4M3 scales, bounded-domain reasoning and an enumeration support an exact FP16 product before the required BF16 narrowing. That conclusion does not cover E8M0 scales with a larger exponent domain, arbitrary BF16 multipliers, or QK/PV accumulations. Those need their own precision argument.

A native argmax case passes ordinary ties but selects positive zero over an earlier negative zero within a vector repeat. A caller requiring first-index equality must test both signed-zero orders, repeats and tails. Canonicalizing only the negative-zero bit pattern can be a candidate repair; adding arithmetic zero is not a proof of preserving subnormal bits. No NaN behavior follows from non-NaN probes.

An HF32 alignment case preserves FP32 RMS and accumulation while modeling operand rounding only for one projection. Its complete-SWA distributions overlap; semantic alignment is not a validated speedup. Keep per-op numerical policy and performance promotion separate.

**Trial to transfer:** build a consumed-output capability probe and an independent domain/bit check, then integrate and measure. Never relax output gates because the primitive is faster.

The residual-stream migration in [fdec622f](https://github.com/hw-native-sys/pypto-lib/commit/fdec622fca946e35756ad51057b15141e361dbdd) keeps the HC stream FP32 across decode stages and removes cast/staging tasks. It changes intermediate rounding and every affected stage interface; it is not bit-neutral simply because precision increases. Its reported 7.4% layer effect is explicitly a single-run rank-local observation with 3–5% variability and a problematic captured rank. Treat it as a historical design/correctness example requiring a matched repeated comparison, not an established promotion result.

## Dependency and live-set controls

**Skills:** 016, 018, 019. **Decision:** separate ordering, allocation retention and resource headroom.

Commit [c80a7e32](https://github.com/hw-native-sys/pypto-lib/commit/c80a7e323e2370eade099e02c5761e1e0455cace) removes direct `quant -> W2 activation` edges while keeping mandatory `quant -> W2 -> activation` reachability. It suppresses buffer-wide scatter tracking only where route rows are unique and a completion fan-in still covers every scatter before combine. EP2 retains 177 tasks while edges fall 727 -> 695. In its strict EP16 comparison, worst dependency live usage falls 15955/16384 -> 14180/16384; headroom grows 429 -> 2204. This is capacity evidence, not automatically latency evidence.

Commit [52cd064c](https://github.com/hw-native-sys/pypto-lib/commit/52cd064c5dc27f58a198f517353fe85576b4751d) scopes routed intermediates to an active receive tile and scatters finished tiles directly, removing a full receive-output slab of about 256 MiB at EP16. It must preserve incomplete rows' standalone output contract. Commit [22304906](https://github.com/hw-native-sys/pypto-lib/commit/22304906fc090dcfbffc7411cd52e00571bea90b) scopes GLM sublayers/layers and bounds launches, addressing a different live-set/launch-field problem. Reducing one slab does not prove that task or dependency pools now fit.

Ring retirement also depends on scope ownership and FIFO watermarks. A completed buffer can remain pinned by its open owner scope or an older live allocation. Creator retention must protect every asynchronous alias reader; execution reachability through a writer does not by itself prove this ownership.

**Trial to transfer:** measure the specific exhausted resource, change the narrow allocation/edge/scope mechanism, then inspect generated metadata and repeated dispatch retirement. Compare actual exit occupancy with capacity; a scope throughput upper bound can exceed capacity without instantaneous overflow.

Commit [0d39ad3c](https://github.com/hw-native-sys/pypto-lib/commit/0d39ad3c8452aec0f731b15cac8804865434e0ba) provides a neutral graph-simplification control: per-writer cache readiness, owner-private output chains and fewer dependency edges retain the original output/cache/state comparisons, while its message reports no wall improvement. The full methodology also reports slower combined edge-removal controls on other baselines. Neither contradicts the capacity result above: edge count, path contribution, metadata pressure and wall time are different outcomes.

## Early staging versus graph order

**Skills:** 017, 016, 001. **Decision:** a producer policy flag is not proof that a consumer was dispatched early.

Commit [b1f5152b](https://github.com/hw-native-sys/pypto-lib/commit/b1f5152b63725914da7e4ce31fdfc8d7db2e6e34) adds early resolve while retaining an explicit projection dependency. Its a2a3 TP4 fastest-rank median change is about 1.42%, comparable to the reported repeat-baseline drift of about 1.37%. It is a limited experimental signal, not a broad performance guarantee.

For each exact consumer occurrence, inspect every direct non-allocation producer. In the inspected runtime, all must be early-resolvable for eligibility. Prove actual staging with consumer dispatch before the maximum predecessor FIN, using the metadata's two-clock-tick tolerance and complete physical rows. A MIX consumer can be only partially staged.

If it is already dispatched, classify the remaining delay as execution gating/pickup/core contention rather than adding flags. If fusion adds an unflagged predecessor, eligibility can disappear even though one gather producer remains flagged. Hints retain normal execution dependencies; deleting a required edge is a different and unsafe explanation for an earlier start.

**Trial to transfer:** one verified policy edit, same device/rank and semantic occurrence, matched PMU-off scheduler-detail comparison and a clean benchmark bracket. Report none/partial/full staging separately from measured latency benefit.

## Communication and wait ownership

**Skills:** 020, 016. **Decision:** publication, visibility, wait registration and final consumption are separate responsibilities.

Commit [b1f4838c](https://github.com/hw-native-sys/pypto-lib/commit/b1f4838c6450f950f9f2e20d134d8afef96b027b) anchors waits to real payload producers and requires gather/reduction to join publication/notification plus wait completion. This is a correctness repair, not a claimed isolated speedup. Commit [b7c33c2f](https://github.com/hw-native-sys/pypto-lib/commit/b7c33c2f2afe486e102758d2bd8cfd260fb8cdcf) combines bounded AIV communication workers, row packets for payload/scales, routed-row balancing, batched stores and independent peer waits. Its A5 EP8 full-MoE results retain cross-rank startup skew, so they cannot be attributed only to communication.

A `defer_wait` repair applies only to a proved core-holding wait cycle after graph and retention checks. The registration task returns control without resuming after readiness. Put later compute/publication in a separate finalize task and preserve transport visibility before notify. Empty ranks can still owe participation in the epoch protocol.

**Trial to transfer:** batch one packet/store domain or split one proved wait cycle, keep every publication/consume edge, then validate skewed routes, empty peers and repeated epochs. Use synchronized step latency when that is the target; fastest-rank alone can hide a regressed peer.

## Exact selection and tail storage

**Skills:** 021, 005, 002. **Decision:** decouple score scheduling from exact-selection granularity without changing K or the comparator.

Commit [232eb66e](https://github.com/hw-native-sys/pypto-lib/commit/232eb66ed308819f06532d3c4803b9d1e4d98a06) assigns score work by query/leaf, reuses bounded score storage, performs local Top-512 selection and merges compact candidates. It rounds the maximum leaf count up to reserve the partial last leaf; floor division would omit storage for valid tail work. Its reported a2a3 TP1 B16/S8 result combines page stacking, coefficient folding, assignment and selection fusion, with unchanged gates.

A historical A2/A3 score load-balancing case keeps an 8K selection leaf but schedules smaller 2K score chunks. The point is independent knobs: a smaller score chunk can shorten the longest worker without increasing expensive leaf-selection frequency. Those sizes are workload-specific.

Commit [b67a5fd6](https://github.com/hw-native-sys/pypto-lib/commit/b67a5fd60ccbc1e7451e8b995293c7f1bc76426b) retains query/coefficient/KV panels, handles odd-S work and sorts short TopK tails separately. Its 8K original-baseline and 128K incremental paired comparisons are different experiments; they do not establish a common original-to-final ratio.

**Trial to transfer:** preserve exact local/global total order, score-index pairing and all requested dense outputs. Test cross-leaf equal scores, fewer-than-K valid candidates and partial final leaves. Include final merge and caller time in the comparison.

## Active work and guard controls

**Skills:** 022, 002. **Decision:** do expensive arithmetic for active data while explicitly publishing required inactive outputs.

Commit [42516bdf](https://github.com/hw-native-sys/pypto-lib/commit/42516bdf4d14fe5244869783a9f5664568803f50) obtains live tokens from the final request offset, limits expensive QKV projection to them, and uses a separate bounded route to zero inactive output rows. It preserves active-row reductions and BF16 rounding. Low-occupancy a2a3 component improvements do not imply the same ratio for a full layer.

A guard replacing a gather/selection with an identity route must check every required index and the runtime ownership/length/position conditions. Endpoints alone do not prove a contiguous interior. Preserve public outputs and completion even when arithmetic disappears. Current-token overlay, causal visibility and zero-token communication are part of the contract.

**Trial to transfer:** run active=0/1/capacity plus tile/page ±1, poison old inactive rows, and change occupancy both directions within one runtime. Compare removed work with added clearing/predicate cost and retain the general fallback.

## Three distinct residency mechanisms

**Skills:** 012, 013, 023. **Decision:** distinguish GM lifetime from L2 cache behavior.

| Mechanism | Storage or behavior changed | Baseline question | Required control |
| --- | --- | --- | --- |
| 012 cache bypass | Whether streaming loads populate L2 | Do unrelated weights evict useful cached data? | Fixed bytes/layout/tiling, one policy edit, real reuse window |
| 013 cache warm | Optional movement of existing GM bytes into L2 | Can a reusable set land before its consumer after eviction? | No warm, useful full warm, anchor placement; real intervening stages |
| 023 resident inputs | Device GM allocation/binding lifetime across host dispatches | Are unchanged weights copied H2D every call? | Initial upload, later bind/H2D, device time and requested end-to-end time separately |

Commit [5de633f6](https://github.com/hw-native-sys/pypto-lib/commit/5de633f65746af72b615a24ec510b24f67c4ae2f) bypasses streamed Qwen3 weights. Its public reported combination with [f1367920](https://github.com/hw-native-sys/pypto-lib/commit/f1367920c644bea1b1999b2444ed4535417ed8aa) is not an isolated bypass gain. NZ layout and bypass are independent even when delivered together.

Commit [edb2d0c9](https://github.com/hw-native-sys/pypto-lib/commit/edb2d0c9ed8f5fa8e8584bdee105354970681cdd) moves an a2a3 SDMA warm earlier than a norm dependency that the cache hint did not actually need. It reports small fastest-rank layer mean gains over interleaved comparisons. A5 warm tasks in [a4d4e7ad](https://github.com/hw-native-sys/pypto-lib/commit/a4d4e7adbd3879afe525f7385e6b87b7708d63d7) use actual load-based SPMD work, not the inspected a2a3 SDMA API; these are not evidence that the same API works on A5. An oversized set can self-evict, and a consumer-only benchmark can remove the original eviction entirely.

Commit [a8a2cb2d](https://github.com/hw-native-sys/pypto-lib/commit/a8a2cb2d34b10f9841f9c9f9e27a183dcffc575d) marks rank-local LM-head weights as stacked-resident storage, uploading once rather than in every dispatch's binding. The reported `bind.args` range falls from 20.9–24.0 ms to 0.0386–0.0444 ms, and rank start spread narrows. Those are transfer/binding effects, not a GEMM arithmetic speedup. The patch also touches mutable cache residency in other entries; transfer that portion only with an independent reset/readback/state argument.

**Trial to transfer:** identify which of the three lifetimes is costly, use only its skill first, and measure that boundary. A resident weight may still stream from HBM, miss L2, use bypass, and be evicted from on-chip buffers.
