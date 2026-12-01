# Portable Lessons from the Complete Source Audit

These notes absorb decision-changing findings from the supplied source collections, including newer and older overlapping case versions. They are self-contained lessons, not instructions to open a model repository or execute its runner. Historical measurements are not rerun here; public revisions in [sources.md](sources.md) remain optional provenance.

## Projection, quantization and output ownership

A projection can reuse one activation tile across adjacent N tiles with separate accumulators while handing smaller bounded fragments to Vector. A larger Cube result does not require an equally large epilogue/FIFO. Grouping output tiles can reduce reloads or merely change waves; count dynamic loops and actual layout, not only the number of scopes.

Packing independent Q/G/K/V outputs along an output axis can improve narrow-matrix occupancy. Preserve channel interpretation, per-group scales, TP shards, output ownership and split/compact cost. A merged INT8 projection being bitwise exact does not qualify a BF16 reassociation. Fusion of gate/up/SwiGLU does not necessarily halve activation loads if the accumulator pairing changes.

For independent packed groups, slice the original backing group before applying its group-local view. Equal total byte count and equal logical dimensions do not establish the same scale-plane ownership. Preserve a producer's narrowing boundary before final output quantization/residual expansion. A late consumer input can turn an attractive epilogue fusion into delayed readiness for an earlier branch.

Rotation/staggering of K-panel order across workers is a separate contention trial, not an automatic pipeline improvement. Integer accumulation and floating accumulation have different reassociation obligations. Greater theoretical reuse or lower byte counts have produced slower measured patches; retain the original formal comparison.

## Stateful scans and speculative recurrence

Chunked gated-state operators can separate input-local gate/key/solve preparation from ordered state propagation and independent outputs reading the correct chunk-entry snapshot. Bigger chunks reduce boundaries but add Gram/solve work, live intermediates and state-snapshot traffic. They need a derived algorithm, not a larger tile constant.

Check solve conditioning using correlated/repeated keys and actual gate ranges. FP16 inverse/factor/state boundaries do not establish equivalence to BF16 or FP32. Square state shapes can hide a transpose: distinguish `[K,V]` and `[V,K]` by asymmetric values and validate the next decode consumer.

Each restored request owns convolution halo, recurrent state, KV/pages and positions. Owner permutation, inactive slots, slot reuse and stateful padding must preserve the state identity. Non-speculative decode does not qualify accepted-prefix commit, rejected-suffix rollback or token snapshots. See [025](../025-recurrent-state-decomposition/SKILL.md).

In drafter/Markov-like chains, context rows, query rows and physical padded rows can all differ. A greedy reduction may split vocabulary work but must preserve the required first-index tie rule, including signed zero, across lanes, tiles and partitions. Confidence arithmetic and exact recurrent IDs have different acceptance domains. A stable zero-weight fixture is not a valid performance substitute for the required nonzero chain.

## Native interfaces and mixed-task retirement

Audit actual generated input/output tensor registration and scalar positions after extending a native ABI. Frontend declaration order need not equal raw argument order. Descriptor/scalar mismatches can compile and first fail as device timeouts. Distinguish raw, formal, system/user workspace addresses and owned intervals; do not guess an offset or relax bounds to accept an allocation.

Explicit tuple outputs, return types, ownership and downstream dependency use require validation through the actual caller. A signature-only specialization defect is version-bound compiler evidence, not a reason to add arbitrary computation to every extern stub.

A mixed kernel can be numerically exact in isolation but retire one AIV lane before Cube's final delivery. Balance initial free credits, every push/pop/release, unused startup slots, final drains and the exit acknowledgement with the real caller. Double-counted initial FIFO credits have corrupted only one panel range on some historical stacks; a smaller panel exposing corruption does not prove the mathematical attention algorithm is wrong.

Match native MMA accumulation/store phases. A final-phase store waiting on a flag never produced by its matmul is a protocol error, not proof that small physical M is unsupported. Validate repeated calls, independent/dependent Vector pressure and changed shapes, not only one frozen output.

## Scale ABI, layout and model boundaries

Two kernels both called MXFP8 can use exponent codes, arbitrary BF16 multipliers or different packed row pitches. Match payload, scale encoding, group size, saturation and loader semantics. Reinterpreting exponent bytes as BF16 is not numeric conversion. Quantization payload/scale checks, pack/unpack round trips and mapped/untouched rows should be independent.

An older exact FP16 dequantization proof for one finite scale domain cannot be transferred after a scale-policy migration. Keep both baseline and candidate on a common valid contract and audit inline helper copies. Typed parent buffers cannot change dtype just because a runtime branch selects another layer; use a supported typed specialization or an explicit converted buffer.

Preserve public active/inactive output domains. Raw metadata can allocate reserved words that no task defines; poison and check the defined region while keeping guards, rather than comparing uninitialized tails to an oracle. Conversely, observing only consumed public outputs can miss an omitted cache/state publication.

## Input refresh, profiling and timing alignment

A resident-versus-refreshed control can materially change device time even when H2D lies outside the timer, because uploads and sentinels alter L2. Match refresh policy or label the difference. Warmup counts alone do not establish equal cache state. Counter event increments can use different hit/miss byte granularities; calibrate before inferring physical bandwidth or byte hit rate.

Device events embedded in replayed graphs can retain stale timestamps or use unsupported combinations of timing/external-event flags. Validate refresh and timing semantics with a controlled injected-delay experiment where appropriate. A common synchronized host-call timer is a different metric, not a silent replacement for device time. Distributed rank-max duration and earliest-start/latest-end also differ.

Archive each capture by invocation/epoch before another call can overwrite it. Compare actual decoded physical rows with expected task/lane counts and complete rank coverage. A named task absent from an exported details table can still have executed; validate its defined output in a bounded replay before calling the task missing.

## Sparse selection, state and long addresses

Exact TopK correctness is conditional on its score table. A device-selected set can be exact for the actual device scores while failing the independent end-to-end score/rank-value gate. A conditioned score-table oracle localizes the cause; it does not authorize accepting the full operator.

For long paged low-bit caches, multiply offsets in a sufficiently wide type before pointer arithmetic. Test non-identity page maps, invalid/partial pages, short and long contexts, odd query tails and the last selection leaf. Separate request-planning visibility from score-loop performance. Source compilation without the executed long-history address path is insufficient evidence.

Local histogram unrolling, invariant configuration, wider chunks and fewer fences can be neutral or regress. Transfer a measured native insight into the PyPTO path with its own correctness/caller bracket; do not relabel a native measurement as a DSL result.

## Runtime resources and repeated integration

Diagnose the first causal error. Scope/heap no-progress, wrong synchronized launch admission, packed-scale corruption and secondary output assertions can form one failure chain but require different fixes. An available-core query bounds a particular target's cooperative launch; a historical simulator limit is not a universal worker count.

Inspect the actual outer caller's scope materialization and FIFO retirement head. A helper flag, isolated single-stage memory budget or closed scope does not prove that asynchronous final consumers released storage. Keep partial-failure state and per-dispatch resource records, then validate a repaired call from a known valid state. Do not lower a legal workload or enlarge all pools merely to hide the cause.

## Scope of external/model evidence

A merged core and a larger preview may differ in solve, dtype, state ABI, quantized checkpoint, serving integration, sampling and shape restrictions. A few matching prompt/token outputs do not establish broad model quality or long generation. Preserve those limits while transferring a kernel mechanism.

Frequency-weighted independent operator costs help prioritize but are not complete-model latency: they omit overlap, state/cache reuse and rank startup. Forced balanced routing or reduced expert counts do not represent general production routing. Keep task-level acceptance scoped to the requested operator; larger integration evidence is required only when the task actually promises that integration.
