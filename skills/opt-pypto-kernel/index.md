# PyPTO Optimization Skill Index

Read [SKILL.md](SKILL.md) first for the shared baseline, profiling, correctness and reporting protocol. Select a numbered mechanism from observed evidence, then open its `SKILL.md`. The numbers are stable identifiers, not a required execution order.

## Route by decision layer

| First question | Evidence to collect | Existing route |
| --- | --- | --- |
| Do identical builds have materially different latency? | Matched inputs/state, profiling mode, cache/device conditions and physical dispatch/start evidence | 001 and [placement diagnosis](references/optimization-methodology.md#stabilize-the-comparison-before-attributing-a-cause); do not assume variance proves a runtime defect |
| Can useful work or a pass be removed? | Logical/useful element counts, actual loop trips, producer inventory and numerical contract | 003–007, 015, 021–022 |
| Are the task/submission boundaries or readiness wrong? | Submit counts, graph edges, critical gaps, workers, physical lanes and mandatory completion | 002, 007, 010, 016–020; 013 for cache-warm placement |
| Do necessary tasks reread operands or waste transfer/buffer capacity? | Generated load/store ledger, memory reports, event lifetime and physical layout | 003, 008–014 |
| Are pipeline waits caused by physical allocation reuse? | Per-pass allocation identities, final addresses/events and extra live storage | 024, with 008/009 for geometry/temporal protocol |
| Does a state chain serialize independent preparation or outputs? | True recurrence, snapshot version, chunk cost and next-consumer state ABI | 025, with 005 for sufficient statistics |
| Does host submission or binding dominate? | Host submit/bind/H2D versus device-only timing | 002 for program-submission coalescing; 023 for stable input residency |

The layers organize decisions, not separate skills. Read [the methodology](references/optimization-methodology.md) for acceptance criteria, rejected assumptions and source-to-skill coverage.

## Scope of the numbered skills

Every numbered entry supports performance optimization of the requested PyPTO kernel/operator. Most entries change its computation, dataflow, layout or execution. 001 is the profiling/selection method, and 019 diagnoses resource pressure before choosing a transformation; neither diagnostic alone proves a speedup. 023 addresses input transfer/invocation cost only when that boundary is part of the target metric. 020 applies only to a distributed operator already in scope. No entry expands a standalone task into model migration, deployment, SDK installation or external publication.

Code fragments use conditional PyPTO/compiler API examples, not repository helper functions. Resolve them against the actual installed version and retain the task's implementation restrictions. Only the repository's standard-library comparison helper (`scripts/compare_results.py`) is referenced as an executable script; it is optional. Public documentation and commit links are historical provenance, not required files or execution dependencies.

## Route by symptom

| ID / skill | Evidence that activates it | Main decision or transformation |
| --- | --- | --- |
| [001-trace-bottleneck-analysis](001-trace-bottleneck-analysis/SKILL.md) | The expensive stage or the reason for a gap is unknown; a locally faster kernel did not improve its caller. | Locate path/gap/pipe; choose one next mechanism |
| [002-task-granularity](002-task-granularity/SKILL.md) | Repeated host program submissions, many short device tasks, an imbalanced worker tail or too little parallel work. | Tune submission/task/chunk/pool granularity while preserving completion |
| [003-shared-preprocessing](003-shared-preprocessing/SKILL.md) | Multiple heads, queries, N tiles or projections repeat preprocessing over identical input bytes and numerical parameters. | Compute a shared transform once in a proven reuse domain |
| [004-matrix-mapping](004-matrix-mapping/SKILL.md) | Vector loops compute many related dot products sharing operands, while Cube capacity is available. | Map related dot products to a useful Cube matrix |
| [005-streaming-state](005-streaming-state/SKILL.md) | Large score/probability buffers dominate GM traffic or heap capacity, and the result admits a sufficient statistic. | Replace full materialization with sufficient streaming state |
| [006-reduction-decomposition](006-reduction-decomposition/SKILL.md) | Normalization, amax, histograms, softmax or statistics spend time in a serial chain or strided vector work. | Map reduction axes, partials and independent accumulators |
| [007-selective-fusion](007-selective-fusion/SKILL.md) | Adjacent stages exchange a large intermediate, duplicate loads, or pay repeated Cube-to-Vector task handoffs. | Remove one intermediate/task boundary with a resource budget |
| [008-cube-tile-budget](008-cube-tile-budget/SKILL.md) | A critical matmul underuses Cube throughput, restreams weights, or hits Mat/Acc/Vec limits. | Sweep M/N/K against real Mat/Acc/Vec allocation |
| [009-pipeline-buffering](009-pipeline-buffering/SKILL.md) | Load, Cube, Vector or FIXPIPE phases serialize despite independent work and enough on-chip storage. | Overlap phases with buffer credits, reuse events and tail drains |
| [010-vector-lane-mapping](010-vector-lane-mapping/SKILL.md) | Cube is fed by serial Vector preparation, one MIX AIV lane is idle, or narrow row loops underuse vector instructions. | Partition useful Vector work across physical AIV lanes |
| [011-physical-layout](011-physical-layout/SKILL.md) | Loads reformat weights repeatedly, payload and scales require separate transfers, or tiny/strided accesses waste bandwidth. | Change actual byte layout, packing, strides or contiguous copies |
| [012-cache-bypass](012-cache-bypass/SKILL.md) | A large weight stream has little useful reuse and pollutes L2 needed by nearby stages. | Avoid L2 pollution from immutable streaming inputs |
| [013-l2-prefetch](013-l2-prefetch/SKILL.md) | A later stage is reload-bound on static reusable weights, with enough independent preceding compute to hide a warm. | Warm a reusable static set early on a supported provider |
| [014-native-primitives](014-native-primitives/SKILL.md) | Generated code contains costly software format conversion or scalarized work that the target may implement directly. | Replace software lowering with a verified supported primitive |
| [015-numerical-equivalence](015-numerical-equivalence/SKILL.md) | Wide intermediates, repeated casts, division or software numeric sequences dominate a validated hot path. | Eliminate numeric cost under an explicit equivalence proof |
| [016-dependency-graph](016-dependency-graph/SKILL.md) | False buffer-wide edges serialize independent work, dependency metadata is large, or an inplace update races a real reader. | Refine semantic ordering and proven redundant edges |
| [017-early-dispatch](017-early-dispatch/SKILL.md) | A consumer has a material handoff gap, and runtime support can stage it before all producer FIN notifications. | Change producer staging policy while retaining wait edges |
| [018-scratch-lifetime](018-scratch-lifetime/SKILL.md) | An ordered graph fails after repeated dispatches or heap reuse, or globally allocated scratch inflates the live set. | Correct allocation ownership, retention and scope placement |
| [019-runtime-capacity](019-runtime-capacity/SKILL.md) | Large or repeated workloads hit capacity limits, long retirement tails, or timeouts with resource-pressure evidence. | Reduce the independently measured exhausted runtime resource |
| [020-distributed-dataflow](020-distributed-dataflow/SKILL.md) | MoE/TP/EP communication dominates, metadata stores are fragmented, or a wait occupies cores needed by a publisher. | Batch peer transfers and repair proven core-holding wait cycles |
| [021-exact-topk](021-exact-topk/SKILL.md) | Score computation, histograms, local selection or final ordering dominate a long-context indexer. | Pipeline exact score selection while preserving its comparator |
| [022-active-work-pruning](022-active-work-pruning/SKILL.md) | Allocated capacity greatly exceeds active rows, ragged sparse blocks are mostly invalid, or one route regresses a distinct size regime. | Prune invalid work and guard measured size-specific routes |
| [023-resident-inputs](023-resident-inputs/SKILL.md) | Repeated host binding/H2D uploads of unchanged model tensors dominate the requested latency. | Retain correctly owned device GM input allocations across dispatches |
| [024-compiler-buffer-isolation](024-compiler-buffer-isolation/SKILL.md) | Independent logical buffers share physical storage and acquire reuse/WAR waits; pipeline depth is ineffective. | Test supported allocation identity/planning with explicit capacity and overlap evidence |
| [025-recurrent-state-decomposition](025-recurrent-state-decomposition/SKILL.md) | Ordered state propagation delays independent preparation/output work or chunk boundaries dominate. | Derive a valid state/snapshot decomposition while preserving continuation and rollback |

## Resolve nearby choices without duplicating skills

| Question | Ownership rule |
| --- | --- |
| Fewer tasks, fewer arithmetic operations, or earlier slice readiness? | 002 owns scheduling and group boundaries; 022 owns inactive arithmetic removal. Cohort/SPMD/worker-pool variants stay in 002. |
| Reuse or fusion? | 003 owns one shared computation across consumers. 007 owns a producer/consumer boundary; apply both only if two distinct changes are needed. |
| Streaming or split reduction? | 005 owns sufficient state that removes full intermediates; 006 owns reduction mapping and partial/merge decomposition. |
| Cube tile, Vector lane or pipeline? | 008 owns fragment geometry/capacity; 010 owns physical lane partition; 009 owns temporal overlap and slot protocol. |
| Layout, bypass, prefetch or resident inputs? | 011 changes bytes/strides; 012 changes L2 population; 013 warms L2; 023 changes GM input lifetime across dispatches. None implies another. |
| Primitive or precision? | 014 changes the implementing instruction path under the same contract; 015 needs a numerical-domain proof for changed internal arithmetic. |
| Graph edge, early staging or allocation lifetime? | 016 owns execution ordering; 017 owns speculative metadata staging; 018 owns creator retention. None proves either of the other two. |
| Resource exhaustion or distributed deadlock? | 019 identifies independent capacities. 020 needs evidence of a communication/resource cycle, after graph and lifetime checks. |
| Compiler buffer identity, temporal slots or GM lifetime? | 024 owns physical allocation/planning; 009 owns asynchronous slot events; 018 owns runtime retention. |
| Streaming or a recurrent algorithm? | 005 carries sufficient statistics; 025 derives state transitions/snapshots and continuation semantics; 002 schedules unchanged work. |
| Generic reduction or TopK? | 006 owns reduction mechanics. 021 owns exact score/index selection, candidate sufficiency and tie order. |

Operator names, platform names, success versus failure, and shape-specific parameter values do not create new skills. Keep those as evidence within the mechanism that changes the decision. All candidates use the parent validation protocol; the protocol is not copied as separate benchmark skills.

## Evidence and portability

[Source registry](references/sources.md) maps S1–S6 and pinned commit links to the absorbed source families. It distinguishes inspected code, reported historical measurements, simulator results, model estimates and correctness/capacity repairs. These are candidate methods; inclusion does not certify a speedup on an unrelated workload.

All procedures and the portable comparison helper are contained here. Discover the actual target callable, timer, comparator and installed PyPTO tooling; no model repository or external skill-script path is required. Public links provide optional historical evidence. Verify backend capabilities and artifact formats against the compilation revision. The sole top-level entry is `SKILL.md`.


## Read only the needed detail

- [Profiling playbook](references/profiling-playbook.md): measurement tier, real task/clock mapping, stage windows, PMU, per-pass IR and in-core controls.
- [Optimization methodology](references/optimization-methodology.md): algorithm/schedule/execution routing, comparison stability, placement evidence and layer-specific acceptance.
- [Historical lessons](references/history-lessons.md): concrete before/after transformations, combined and negative controls, numerical and version limits.
- [Source/evidence registry](references/sources.md): source-family coverage and public pinned commits. This is provenance, not a dependency on the original material.
- [Measurement contract](references/measurement.md): arbitrary baselines, formal versus diagnostic timers, residency/state and portable comparison records.
- [Compiler controls](references/compiler-controls.md): conditional API, planner/buffer, AIV, predication, barriers and compile-cache controls.
- [Portable cases](references/portable-cases.md): combined lessons from full source/case and scenario audit, including recurrence and raw ABI.
- [Coverage audit](references/coverage.md): original and additional material mapped to skills, with explicit packaging/orchestration exclusions.
