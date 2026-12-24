# Sources, Coverage and Evidence Boundaries

Original collection inspected on 2026-11-16 against historical operator revision `7c8de1d59505e25aa1bf13b3f582aaa9ffe19f59`. The methods and worked lessons are included in this collection. No procedure requires the original notes, a particular workstation directory or a locally installed copy of the source skills. Public documentation and pinned commits provide optional provenance and deeper implementation details; historical measurements have not been rerun here. The additional full performance methodology and the related historical commit evidence were distilled on 2026-11-17.

The source-topic audit is in [coverage.md](coverage.md). The original version did not fully reconcile every long case/scenario topic; the current method-level audit explicitly includes those families and excludes only packaging/installation/search infrastructure from operator methodology. No historical NPU result was independently rerun. The [portable comparison helper](../../../scripts/compare_results.py) lives at the repository root `scripts/` directory and uses only the standard library. Old export/install helpers and version-bound repro scripts are not runtime dependencies.

## Coverage of the source families

| Source family | Content absorbed into this collection | Where an agent uses it |
| --- | --- | --- |
| S1: supplied operator optimization notes and method catalog | Shared preprocessing, matrix mapping, bounded streaming, task pools, live-memory tiling, primitives, physical units, numerical proofs, selective fusion and reductions; A2/A3 positive/negative controls | 002–015 and 021–022; the self-contained [historical lessons](history-lessons.md) contain the decision-changing cases |
| S2: performance-related analysis skills | Benchmark/capture protocol, critical path, finite-core scheduling, throughput accounting, in-core profiling, tile sweeps, early dispatch, dependency liveness and manual-scope lifetime | Parent workflow, 001, 008, 016–020; the [profiling playbook](profiling-playbook.md) contains collection and interpretation steps |
| S3: official Debug and Tune guides | Broad-to-narrow evidence collection, task-timing slots, schedule/pipe separation, scope stats, constrained tiles and cache warming | Parent, 001, 008–009, 013, 016–020 |
| S4: operator optimization history | Concrete transformations, launch geometry, interface propagation, acceptance changes, reverts, capacity-only results and input residency | Pinned commit table below and corresponding historical lesson; 023 owns cross-dispatch H2D removal |
| S5: supplied full performance methodology | Algorithm/schedule/execution classification; matched-build variance and placement evidence; profiling perturbation; dynamic transfer/slot ledger; generated-artifact controls; quantitative acceptance and negative outcomes | [Decision-layer methodology](optimization-methodology.md), parent/index routing, 001–003, 005, 007–009, 011, 015–017, 020 and 022 |
| S6: additional standalone-operator scenario and case material | Portable contracts/adapters, per-pass IR, allocation/planner isolation, local/global FIFO depth, predicates/barriers, stateful scans and priority by exposed contribution | [Coverage audit](coverage.md), compiler/profiling/measurement references, portable cases, 024–025 and matching existing mechanisms |

The S1 method labels retained in child evidence map as follows: M01 -> 003; M02 -> 004; M03 -> 005; M04 -> 002; M05 -> 008/009; M06 -> 014; M07 -> 011; M08 -> 015; M09 -> 007; M10 -> 006. These labels identify origins, not missing resources that must be loaded. Cases with combined or stage-only evidence do not establish independent speedups for each method.

## S5: absorbed full methodology

The supplied methodology is distilled into [optimization-methodology.md](optimization-methodology.md); the original file is not a dependency or a linked workstation resource. Its technique coverage maps to existing mechanism skills, so no algorithm/schedule/execution duplicates were added.

The synthesis retains conditions that affect decisions rather than universalizing historical observations:

- Same-binary variance requires controls; placement is a hypothesis until readiness, compatible resources and causal events support it.
- An off-path task can still delay critical work through core/bandwidth/heap contention.
- Fixed memory limits, transfer widths, pipeline lag rules and PMU behavior belong to a target/configuration/revision. The selected backend and generated artifact remain authoritative.
- A GM mailbox can be necessary under one topology and replaceable by a supported direct mixed-core channel under another; ownership and visibility still need proof.
- Generated kernel equality alone does not imply whole-program equality. Include orchestration, descriptors, launches and runtime settings before dismissing a source rewrite as behaviorally neutral.
- Historical percentage ranges and combined or single-run figures are planning/evidence notes, not gain ceilings, additive budgets or promotion criteria.

## S2: absorbed analysis procedures

Critical-path reconstruction, utilization accounting, finite-resource scheduling, in-core collection, cube budgeting, actual early staging, graph liveness and allocator retention have been incorporated into the numbered skills and profiling reference. Their original repository wrappers, script locations, default model entries and execution conventions are not dependencies of this collection.

## S3: official documentation

The official [Debug and Tune overview](https://www.pypto.ai/pypto-lib/debug-and-tune/) and linked guides were consulted. Resolve changing APIs against the actual compilation revision rather than assuming website main equals the build that ran.

| Official guide | Absorbed use |
| --- | --- |
| [Performance tuning](https://www.pypto.ai/pypto-lib/debug-and-tune/performance-tuning/) | Parent workflow, task/in-core split, PH001 and PMU hypotheses |
| [Task-timing slots](https://www.pypto.ai/pypto-lib/debug-and-tune/task-timing-slots/) | 001 and playbook: guarded stage tags, dispatch-to-FIN versus finish deltas |
| [Dependencies and scheduling](https://www.pypto.ai/pypto-lib/debug-and-tune/dependency-and-scheduling/) | 001/002/016–018/020: task shape, ordering, dispatch and retention |
| [Ring heap and scope stats](https://www.pypto.ai/pypto-lib/debug-and-tune/ring-heap-and-scope-stats/) | 018/019: scope ownership, FIFO retirement, effective capacities and counter interpretation |
| [Cube tile tuning](https://www.pypto.ai/pypto-lib/debug-and-tune/cube-tile-tuning/) | 008: memory reports, analytic screening and measured funnels |
| [L2 prefetch](https://www.pypto.ai/pypto-lib/debug-and-tune/l2-prefetch/) | 013: supported API, useful set, one context/scope and anchor placement |
| [In-core simulator profiling](https://www.pypto.ai/pypto-lib/debug-and-tune/incore-simulator-profiling/) | 001: generated artifacts, true control work and pipe validation |
| [CCE in-core profiling](https://www.pypto.ai/pypto-lib/debug-and-tune/cce-incore-profiling/) | 001: event semantics, ABI, per-core ownership and reconciliation |

## S4: distilled optimization commits

Recent and older `Perf:` commits plus related fixes/reverts were examined. The table distinguishes reported measurements from capability, correctness, capacity or design evidence. Selected changed regions were inspected directly for `7c8de1d5`, `5de633f6`, `f1367920`, `873aad6f`, `42516bdf`, `89f27724`, `b1f5152b`, `81d336f2`, `0b128db5`, `00ae220e`, `a0d1c3e0`, `c80a7e32`, `df9f4d30`, `a8a2cb2d`, `98b21ac6` and `1cb3e560`. Other entries are grounded in commit messages and changed-path inspection; no full historical repository audit or independent performance rerun is claimed.

Pinned links below are optional historical provenance. Operator code paths and executable helper locations are deliberately omitted; the distilled procedures are contained here.

| Historical commit | Transferable lesson | Evidence scope and limitation |
| --- | --- | --- |
| [7c8de1d5](https://github.com/hw-native-sys/pypto-lib/commit/7c8de1d59505e25aa1bf13b3f582aaa9ffe19f59) | 003: share quantized input payload/scales and remove chunk copies | A5 1024-token CP1/CP2 public prefill medians reported; worker-count changes are included. |
| [a18654d2](https://github.com/hw-native-sys/pypto-lib/commit/a18654d21c128d43d9823cbd26363481408eef1c) | 002/007: bounded prefill pools, per-worker loops and output epilogue fusion | A5 prefill/MoE medians include HF32 correctness-policy alignment; not an isolated speedup for one mechanism. |
| [79be1fd0](https://github.com/hw-native-sys/pypto-lib/commit/79be1fd05d545ac366d758750d2be3650848cf5f) | 002/022: bound small-token work and retain large-capacity paths | a2a3 B1/S6 TP1 8K CSA median reported; includes multiple changes and a staging correctness repair. |
| [f1367920](https://github.com/hw-native-sys/pypto-lib/commit/f1367920c644bea1b1999b2444ed4535417ed8aa) | 002: split SPMD groups at consumer cast-slice boundaries | Single-card B16 layer median measured jointly with cache bypass; excludes serving/LM head. |
| [5de633f6](https://github.com/hw-native-sys/pypto-lib/commit/5de633f65746af72b615a24ec510b24f67c4ae2f) | 012: bypass streamed projection weights to preserve reusable L2 data | Policy patch; paired combined measurement is in f1367920, not independent bypass evidence. |
| [31ed39ac](https://github.com/hw-native-sys/pypto-lib/commit/31ed39ac175c453cdbfcc48bdade045797a27a64) | 008/009/011: separate load/compute fragments, pipeline and parent strides | Single-core a2a3 CAModel medians only; full-prefill device wall unmeasured. |
| [8bbc8f5c](https://github.com/hw-native-sys/pypto-lib/commit/8bbc8f5ca6ac3fd72f9004f509099083d5be10c3) | 008/014: retain L1 activations, K views and packed native output | A5 native projection leaf means reported; no complete model claim. |
| [18242c49](https://github.com/hw-native-sys/pypto-lib/commit/18242c49379d08f57715b1006b4049ff1ef1b7db) | 011: inline scales in packed cache records and publish the final layout | Same-card A5 kernel-duration comparisons; compressed publication has a cost; not end-to-end latency. |
| [873aad6f](https://github.com/hw-native-sys/pypto-lib/commit/873aad6fe650e4c6fdefd117361d770616479799) | 006/009/021: independent histograms, reuse events and wide page offsets | Ascend950DT isolated C2 score-select medians versus a correctness-repaired baseline; combined changes. |
| [b67a5fd6](https://github.com/hw-native-sys/pypto-lib/commit/b67a5fd60ccbc1e7451e8b995293c7f1bc76426b) | 003/009/021: retain queries/KV and handle short TopK tails separately | a2a3 full Indexer paired experiments; 8K original-base and 128K incremental results are different comparisons. |
| [bd131558](https://github.com/hw-native-sys/pypto-lib/commit/bd13155800b071edb7449612e5def5ff763a7ffa) | 008/021/022: general row tiling, page slots and vectorized exact merge | A5 resource-constrained ideal schedule estimates; not end-to-end latency, and batch-12 slightly regresses. |
| [42516bdf](https://github.com/hw-native-sys/pypto-lib/commit/42516bdf4d14fe5244869783a9f5664568803f50) | 022: bound QKV by live request offsets and explicitly clear inactive rows | a2a3 TP8/EP8 component medians at low occupancy; not whole-forward results. |
| [ea95a4aa](https://github.com/hw-native-sys/pypto-lib/commit/ea95a4aa6e11a976755e85f7ec7cc982e6e3a6c7) | 004/010: compare engine mapping with a compensated vector-row-dot route | a2a3 component and separate whole-model results; not direct evidence that Cube mapping wins. |
| [a1c2648f](https://github.com/hw-native-sys/pypto-lib/commit/a1c2648f592a291304d6e202d48f3cfaedbab11f) | 010: batch Index-Q register postprocessing | Operator-specific optimization source; derive actual lane/row ownership before reuse. |
| [54c15593](https://github.com/hw-native-sys/pypto-lib/commit/54c155933616276495f50104ff72fb79c224d45d) | 010: explicit AIV shards and lane-local scale/output offsets | Correctness/API repair; no standalone latency claim. |
| [5354fd6f](https://github.com/hw-native-sys/pypto-lib/commit/5354fd6f0bc717932ae59a626dabe4071d203cda) | 007: fuse output projection/reduction with HC epilogue | A5 C1A reuse decode/prefill medians; reference/error-budget changes must be audited before reproducing. |
| [77e253ea](https://github.com/hw-native-sys/pypto-lib/commit/77e253ea1e8aa14d58d9d29118a8cf205687f9ac) | 007: historical HC-pre fusion candidate | Superseded by f6edcc9e because overall performance regressed; not a recommended default. |
| [f6edcc9e](https://github.com/hw-native-sys/pypto-lib/commit/f6edcc9e3ee38de7115f90c27b6d9a1ba1c1df54) | 007: retain the negative integrated fusion control | Revert of 77e253ea; preserves unrelated HC-head work. |
| [89f27724](https://github.com/hw-native-sys/pypto-lib/commit/89f2772415a3a346975c74f9a1227c0fa3178c4d) | 016: remove a redundant inferred tensor edge with an existing mandatory path | a2a3 TP1 small median change with baseline drift; graph proof is essential. |
| [b1f5152b](https://github.com/hw-native-sys/pypto-lib/commit/b1f5152b63725914da7e4ce31fdfc8d7db2e6e34) | 017: early-resolve a producer while retaining its explicit wait | a2a3 TP4 fastest-rank signal comparable to baseline drift; not robust universal gain. |
| [22304906](https://github.com/hw-native-sys/pypto-lib/commit/22304906fc090dcfbffc7411cd52e00571bea90b) | 018/019: localize scratch/scopes and bound launch counts | Capacity and correctness fix; larger launch cases remain outside its scope. |
| [b7c33c2f](https://github.com/hw-native-sys/pypto-lib/commit/b7c33c2f2afe486e102758d2bd8cfd260fb8cdcf) | 002/020: bounded communication workers, packetized scales and independent waits | A5 EP8 full MoE lowest per-rank medians; cross-rank skew limits attribution to communication alone. |
| [c223be46](https://github.com/hw-native-sys/pypto-lib/commit/c223be46b30a0c3aeec53aec1e87d21b6d02754f) | 020: batch metadata/transfers and notify after payload completion | A5 EP8 single-capture kernel costs along a dependency path; excludes scheduling gaps. |
| [b1f4838c](https://github.com/hw-native-sys/pypto-lib/commit/b1f4838c6450f950f9f2e20d134d8afef96b027b) | 016/020: anchor waits to payload producers and join publish plus wait | Correctness repair; no isolated performance claim. |
| [a4d4e7ad](https://github.com/hw-native-sys/pypto-lib/commit/a4d4e7adbd3879afe525f7385e6b87b7708d63d7) | 013: cache residency matters, but distinguish warming implementations | Historical A5 load-based SPMD warm, not the current SDMA prefetch API; do not infer A5 SDMA support. |
| [edb2d0c9](https://github.com/hw-native-sys/pypto-lib/commit/edb2d0c9ed8f5fa8e8584bdee105354970681cdd) | 013: place an SDMA warm before the eviction-to-consumer deadline | a2a3 eight-card layer fastest-rank means, with interleaved comparisons; different from A5 load-based warm. |
| [b64e8695](https://github.com/hw-native-sys/pypto-lib/commit/b64e8695c2a4609ff99854011ece13d0f4e389f3) | 011/014: avoid redundant index staging when a supported direct access path suffices | Operator-specific gather source; measure real access pattern rather than assuming GM direct access always wins. |
| [6b6c85ef](https://github.com/hw-native-sys/pypto-lib/commit/6b6c85ef9cc2541763f765d91cb5e2b098b4c68d) | 014/015: consumed native projections with poisoned-tail validation | Opt-in functional routes; model callers retained their existing path at this revision. |
| [aadd8ec1](https://github.com/hw-native-sys/pypto-lib/commit/aadd8ec12271189ac43c614941998312902afa7f) | 015: precise normalization and compensated projection accumulation constrain optimization | Correctness repair, not permission to trade away precision for speed. |
| [2af6b46b](https://github.com/hw-native-sys/pypto-lib/commit/2af6b46beb7626f990235915b9a04a421d6715cb) | 015/021: query precision and tie-policy changes require a version-bound contract | Includes explicit output-comparison policy changes; do not import those tolerances into an optimization trial. |
| [81d336f2](https://github.com/hw-native-sys/pypto-lib/commit/81d336f28b771886e5a68d30d83a1d799bcb7903) | 004: query-pair/block-diagonal Cube score reduction | Design plus reported a2a3 full-CSA result; score-outlier acceptance changes, so not evidence under unchanged old gates. |
| [1f506ee8](https://github.com/hw-native-sys/pypto-lib/commit/1f506ee89e4843d6226c7f021813526f5eaf5b6c) | 003/005/021: six-query panel reuse and bounded streaming selection | Guarded TP1/S6 route; reported cleanup is an incremental comparison, not additive to earlier speedups. |
| [0b128db5](https://github.com/hw-native-sys/pypto-lib/commit/0b128db5103c54e25c93111b0e64207babc3d073) | 003: decode a bounded packed cache once across queries | A5 packed-prefill4096 mean reported; include unused cache rows and decoded scratch in crossover decisions. |
| [00ae220e](https://github.com/hw-native-sys/pypto-lib/commit/00ae220ea9e4f4c41401d0d9e97dd080b3b621c3) | 003: hoist per-forward positional metadata across compatible layers | 43-layer a2a3 fastest-rank medians include early-resolve policy changes. |
| [a0d1c3e0](https://github.com/hw-native-sys/pypto-lib/commit/a0d1c3e0d2630bffdaa1f136d781a0698712867c) | 009: include first-K loads with initializing accumulation in the pipeline | a2a3 paired kernel and full-forward results; already-folded branches can be neutral and later launch forms have lowering restrictions. |
| [5922ad68](https://github.com/hw-native-sys/pypto-lib/commit/5922ad68a8f766368ecfdec5f5b08880080131eb) | 002: compare finite-core launch order and critical-wave admission | a2a3 TP4 CSA paired result combines launch ordering, pool sizing and task decomposition. |
| [df9f4d30](https://github.com/hw-native-sys/pypto-lib/commit/df9f4d302d70aab49977ea9e2ef67829e07528ab) | 002: bound synchronized cohorts and stride by actual width | a2a3 HCA/CSA mean/tail improve while fast-mode medians worsen; metric tradeoff is part of the result. |
| [232eb66e](https://github.com/hw-native-sys/pypto-lib/commit/232eb66ed308819f06532d3c4803b9d1e4d98a06) | 021/005: compact leaf TopK and ceil-divided partial-leaf storage | a2a3 CSA paired means with unchanged gates; page stacking, coefficient folding and assignment are combined. |
| [c80a7e32](https://github.com/hw-native-sys/pypto-lib/commit/c80a7e323e2370eade099e02c5761e1e0455cace) | 016/019: remove proven transitive and buffer-wide redundant edges | Same task count, fewer edges and lower dependency-pool live usage; no isolated latency claim. |
| [52cd064c](https://github.com/hw-native-sys/pypto-lib/commit/52cd064c5dc27f58a198f517353fe85576b4751d) | 018/019: tile-local routed scratch and direct scatter without full recv_y | About 256 MiB slab removed at EP16; capacity effect, not an established speedup. |
| [a8a2cb2d](https://github.com/hw-native-sys/pypto-lib/commit/a8a2cb2d34b10f9841f9c9f9e27a183dcffc575d) | 023: preserve immutable rank-local weight allocations across dispatches | Historical source paths; reported bind/H2D and rank-start effects, not device arithmetic acceleration. Mutable cache changes require separate proof. |
| [98b21ac6](https://github.com/hw-native-sys/pypto-lib/commit/98b21ac63dee6a380818a2c5c98755b098fcb341) | 003/009: retain CMP KV across delayed QK/PV with a three-slot Mat ring | TP1 long/short profiling-off comparisons; timings used a prototype before final specialization. TP4 remains on the original route. |
| [2257c821](https://github.com/hw-native-sys/pypto-lib/commit/2257c8215b95cf2497ab5373c7beef30b75ce46b) | 003/009/016: retain RAW KV and split the shared cache-writer join | Reuse reaches TP1/TP2/TP4 but reported timing covers TP1; dependency split is a separate incremental result. |
| [0d39ad3c](https://github.com/hw-native-sys/pypto-lib/commit/0d39ad3c8452aec0f731b15cac8804865434e0ba) | 016: exact writer readiness and private output chains | Graph/path simplification with unchanged comparators; the commit reports neutral wall time. |
| [1cb3e560](https://github.com/hw-native-sys/pypto-lib/commit/1cb3e560eefd9a2c18a3f8fc09643dafea723794) | 003: row-local quantization at cache publication removes history rescans | Historical end-to-end cache representation migration; equivalence requires the same independent per-row quantization contract. |
| [fdec622f](https://github.com/hw-native-sys/pypto-lib/commit/fdec622fca946e35756ad51057b15141e361dbdd) | 015: wider residual stream across all affected boundaries | Numerical/interface migration; reported layer percentage is explicitly single-run and rank-local with capture/variance limitations. |
| [fd91568d](https://github.com/hw-native-sys/pypto-lib/commit/fd91568d7fff6ed956978a2070529c4d6cc21a5b) | 002: compose main decode and verification into fewer host submissions | Historical critical-rank host decode measurement, not a device-kernel speedup. |
| [6f9896f7](https://github.com/hw-native-sys/pypto-lib/commit/6f9896f7dbe54f3bc64e2c0eae07100d5a52fd81) | 002: compose MTP into the per-rank L2 callable and retain wrappers | Submission-count reduction; source explicitly claims no material earlier steady-state speedup and no new NPU replay after path-only rebase. |
| [2a1809ff](https://github.com/hw-native-sys/pypto-lib/commit/2a1809ffd651cc59e1eb63ec045d3af7c6713522) | 007/020: publish attention output directly into a collective dataflow | Source-reported fastest-rank means combine publication/scheduling changes; not proof of zero-copy or isolated fusion gain. |
| [f257ecc0](https://github.com/hw-native-sys/pypto-lib/commit/f257ecc0ac1851c26995652f5f5ccd82f0822d1e) | 015: divide short merge coefficients before broadcast; 020: publication worker geometry | Different scopes/baselines measured independently; rounding reassociation and notification thresholds require validation. |
| [22263deb](https://github.com/hw-native-sys/pypto-lib/commit/22263debc662223b5c1812557625e8605ace4c50) | 002/003: group token tiles around one shared weight panel | A2/A3 interleaved full-attention result includes scheduling and load reuse; four-tile grouping is neutral and lengthens static CPM. |

## Reconciliation and maintenance

- Preserve both median and mean because source documents choose different headlines. Keep one declared primary metric per experiment; never combine fastest-rank, cross-rank-max, task duration, ideal schedule or serving metrics into a single speedup.
- Runtime/API statements are revision-bound. In particular, source notes disagree about dependencies on the `for pl.spmd` spelling; resolve current source/tests or use the supported captured context-manager form. Check target support before a native/FP4/MX, split-AIV or SDMA experiment.
- Hardware capacities, GM access granularity, cache lines, recommended transfer widths, layout legality and allocator alignment are separate quantities. Resolve them from the selected backend and generated build, not historical constants.
- Extend a matching mechanism when new evidence arrives. Add a new numbered directory only if its trigger, transformation and correctness obligation cannot be represented by an existing skill. Keep IDs stable; do not split the same method by operator, device or outcome.
- Keep raw logs/builds outside the collection. Include workload, revisions, evidence type, regressions and recheck conditions when retaining a new finding. A compile-only probe, correctness fix or capacity repair must not be promoted as measured operator speedup.
