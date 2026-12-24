# Source Coverage and Deduplication Audit

This is a method-level coverage record, not a claim that every historical parameter trial was copied or independently reproduced. The initial collection extracted main mechanisms and representative cases; this audit expands the previously incomplete long-case and scenario coverage. Procedures and important counterexamples are included locally. Source directories, installation paths and source-runner APIs are not dependencies.

## Original optimization collection

| Material group | Absorbed methods and caveats | Destination |
| --- | --- | --- |
| A2/A3 optimization notes | Stage-specific granularity; request KV union; contiguous versus sparse copies; ragged pruning; live Mat/Acc/Vec; cast boundaries; FIFO ownership; inplace WAR; runtime queues/pools; short/long/mixed state | 002–003, 007–009, 011, 015–022 and historical lessons |
| Full performance methodology | Work/schedule/execution routing; baseline variance; profiling perturbation; generated-code no-op controls; useful work; exact readiness; mailbox versus reusable storage; conditional ring depth and nonadditive gains | Parent, optimization methodology, profiling, 001–003, 005, 007–009, 011, 015–017, 020, 022 |
| Ten core method cards and extensions | Shared preprocessing, matrix mapping, sufficient state, pools, resource tiling, supported primitives, physical units, numerical proofs, fusion and reductions | 002–015; extensions merge into the same mechanism rather than operator-specific duplicates |
| Measurement reference | Input/build/acceptance seals; refresh/resident controls; task/caller/distributed metrics; sample presence; ranking and noisy controls | Parent and measurement reference; shared `scripts/compare_results.py` |
| Sparse MLA case versions | Reuse across heads/queries, bounded selected cache, native consumed-output probes, split FIFO startup, direct/fused gather counterexamples, ABI/output liveness, calibrated cache counters | 003–005, 007–011, 014–015, 018; portable cases |
| C2A full case versions | Group-packed scales, shared projection inputs, query retention/layout, independent request score/select chains, co-start/cohort controls, native raw ABI, reciprocal/subnormal proofs, output publication and final acknowledgements | 002–003, 007–017, 021–024; portable cases |
| SWA case versions | Cache scale/pitch ABI, typed parent propagation, masks/sinks, direct one-window route, full-index guards, cache-publication pools, generic specialization extents and admission versus packing | 002–003, 005, 007–015, 020–022; portable cases |
| Native low-bit Indexer case versions | Wide page arithmetic, visible request planning, reused Q/K, paired L1/L0/Acc events, exact histogram/threshold/tie rules, defined metadata/workspace intervals, native-to-DSL qualification | 006, 009–011, 014–015, 021; portable cases |
| HC/HF32 case versions | Per-op operand rounding versus FP32 statistics/accumulation; compact operand/Acc pitches; partial rows; parameter controls and integrated regressions | 008, 011, 014–015; portable cases |
| LM-head case | Selected verification rows, exact first-index/signed-zero selection, input/view contract, tiny pool caps, valid identity guards, real resident control and pipeline ownership | 002, 009, 011, 014–015, 021–023; portable cases |
| Decode-chain/MoE case | Frequency-weighted priority, startup skew, runtime persistence versus residency, row buckets, consumer-side low-bit decode, failed deeper fusions, synthetic/full-forward limits | Measurement; 002–003, 007–011, 014–015, 019–023 |
| Drafter/Markov case | Distinct row domains, bounded metadata, exact greedy recurrence, store phases, nonzero independent oracle, epochs across physical passes, mixed retirement and route/quantization policy | 002, 006, 009, 011, 015, 020–022, 025; portable cases |
| GLM component comparison | Rounding-boundary mismatches, adapter precision scope, refresh and capture identity, active rows and state epochs, exact allocation diagnosis and process failure status | Measurement; 001, 008, 011, 015, 019, 021–022; portable cases |
| Two minimal compiler reproductions | Loop-carried row/column state splitting; a consumed Vec-to-Mat roundtrip; compare split/no-split and prove only the reached compile stage | 001, 009–010, 014, 024; capability-probe procedure, not an outdated mandatory binary |
| Knowledge/gap reporting | Separate hypothesis/compile/device/stage/caller evidence, retain failures and recheck triggers, reduce against an independent reference, keep implementation restrictions | Parent, compiler controls, sources and measurement |

## Additional scenario material

| Material group | New or clarified content | Destination |
| --- | --- | --- |
| Optimization and performance-analysis entry skills | Actual callable/verifier/edit scope, environment/import identity, formal versus diagnostic metrics, resource ownership, no full-suite profiling gate, evidenced plateau and portable findings | Parent and measurement/profiling references |
| Environment and measurement notes | Worker/validator capability distinction, real data/metric ownership, failed invocation status, preserving existing config, no default input or scoring tool imposed | Parent and measurement reference |
| Compiler/API controls | Backend-effective cache policy, SDMA provider, tile/stage trip counts, explicit allocations/slots, separate local/global FIFO depth, AIV ownership/bridges, predicates and hard/soft barriers, planners and compile-cache identity | Compiler controls; 008–010, 012–014, 017, 019, 022, new 024 |
| Ring/scope lifetime note | First causal failure, head-consumer progress, per-dispatch archival, actual outer scope depth, partial mutation, pool versus total HBM and repeated retirement | 018–019 and compiler controls |
| Method/case catalogs and overlapping case versions | Reconciled shared mechanisms and newer correctness qualifications; no second copy of ten equivalent method cards | Existing skills plus portable cases |
| Experiment-priority note | Real skewed packed work, non-overlapping phase contribution, conditional Amdahl estimate, structural-before-sweep priority and scoped external comparisons | Parent and measurement reference |
| Projection/pipeline case | Adjacent N tiles with bounded Vector delivery, output-axis fusion, independent K stagger, FIFO depth ownership, lower byte counts that regress, Split-KV composition costs | 002–004, 007–011, 015, 024; portable cases |
| Stateful chunked case | Serial state versus independent preparation/output snapshots; chunk/solve cost, correlated keys, transpose-hidden state, halo/restore/owner/padding and speculation | New 025 and portable cases |
| Portable comparison helper | Context/case/validation/sample checks and median distribution report | Shared repository-root scripts/compare_results.py, validated separately |

## Deliberate exclusions and boundaries

- Installation/import instructions and UI metadata describe packaging, not operator optimization. They are not carried into the generic workflow.
- Export tooling duplicates packaging infrastructure and is not required for optimizing or copying this directory. All local Markdown links stay inside the collection instead.
- Search/goal orchestration, fixed local artifact conventions, account/resource-lock environment variables and externally publishing issues are scenario operations. The collection retains task-owned resource/verification boundaries without importing that infrastructure or its permissions.
- Model/checkpoint/serving migrations are case evidence. Their deployment rules, exact acceptance datasets, sampling configurations and host paths are not new requirements on a standalone kernel task.
- Old compiler repro scripts and historical capability restrictions are not universal tests. Their reduced questions and split/no-split/consumed-output controls are absorbed; retest against the actual installed compiler before using a workaround.
- Historical speedups, resource constants and baseline-specific negative trials remain scoped observations. This audit does not claim fresh NPU measurements, complete model equivalence or current support for every old/new API spelling.

## Deduplication rule

024 isolates compiler-managed physical allocation/planning; 009 owns temporal slot events and 018 runtime GM retention. 025 derives a state-dependent algorithm/snapshot decomposition; 005 owns streaming sufficient statistics and 002 schedules unchanged work. Other newly absorbed techniques extend an existing skill. Public provenance can identify a source case without making that repository's script, code path or runner part of the method.
