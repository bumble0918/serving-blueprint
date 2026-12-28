# 05 — Streaming State, Reductions, Exact TopK & Recurrent Chains

## Online Softmax & Streaming Attention

- **Sufficient statistics**: Carry max `m`, denominator `l`, weighted numerator `a`:
  - `m_new = max(m, max(s))`, `alpha = exp(m - m_new)`, `p = exp(s - m_new)`
  - `l_new = alpha * l + sum(p)`, `a_new = alpha * a + p @ V`, output `a / l`.
- **`-inf - -inf` NaN hazard**: Empty or all-masked partitions initialized with `m = -inf` produce `exp((-inf) - (-inf)) = NaN`. Guard empty/all-masked tiles explicitly. An attention **sink** contributes to the denominator `l` only (no value vector).
- **Streaming memory sizing example**: `4096 queries × 640 selected keys × 512 channels × 2 B (BF16) = 2.5 GiB` logical intermediate. Processing a **512-query chunk** drops that tensor to **320 MiB** (+ **1.25 MiB** INT32 index storage; other outputs and runtime arena remain). Ensure final reader finishes before next chunk overwrites scratch.
- **Single-window SWA 128-key tile**: Fits in **1 tile**, eliminating recurrence overhead — keep denominator and reciprocal in **FP32**, and re-verify BF16 probability rounding and sink policy against the independent accuracy gate.
- **Trip-count check**: A streaming loop executing once on short histories removes no scan; an added max pass can slow it down.

## Reduction Decomposition & SplitKV Ordered Merge

- **Independent accumulators first**: Distribute consecutive additive iterations across several accumulators within one worker and merge once (check FP reassociation and integer histogram bin width before overflow).
- **Valid softmax partial merge**: For partials `(m_i, l_i, a_i)`, compute `m = max_i(m_i)`, `l = sum_i(exp(m_i - m) * l_i)`, `a = sum_i(exp(m_i - m) * a_i)`. Plain sums of normalized outputs are wrong.
- **SplitKV ordered merge caveat**: Fixed merge overhead creates a shape-dependent crossover; changed local accumulation order can pass operator tolerance while altering speculative proposals/outputs (test Target and Drafter separately against fixed KV).

## Exact TopK Selection (`232eb66e`, `b67a5fd6`, `bd131558`)

- **Leaf rounding trap (`232eb66e`)**: Always **ceil-divide** max leaf count: `ceil(valid_candidates / leaf_width)` — **floor division `//` drops the partial trailing leaf**. Initialize unused tail entries with the required sentinel.
- **Decouple score chunk from selection leaf**: Example historical A2/A3 tuning used **2K score chunks** feeding an **8K selection leaf** — balances score workers without increasing expensive leaf-selection frequency.
- **Exact local Top-512 merge**: Under a single consistent global total order (including tie-break and special-value policy), every discarded element has ≥ K elements ahead of it in its leaf, so merging local **Top-512** preserves exact global order. Test cross-leaf equal scores, fewer-than-K valid entries, empty rows, and keep any caller-requested dense score outputs.
- **Tie-policy version check**: Historical V4 and V4.1 tie policies differ; verify exact tie contract (including signed zero).
- **Wide pointer arithmetic (`873aad6f`)**: For long paged low-bit caches, multiply offsets in a **sufficiently wide integer type** before pointer arithmetic. Test non-identity page maps, invalid/partial pages, odd query tails, and the last selection leaf.
- **Score-table isolation**: A device TopK can be exact for device-computed scores while failing the end-to-end oracle; a conditioned score-table check localizes the cause without certifying the full operator.

## Recurrent & Speculative State Decomposition

- **Separate chain from independent work**: Write `state[i+1] = F(state[i], input[i])` and record whether each output reads pre-update `state[i]` or post-update `state[i+1]`. Move input-local projections/gates out of the serial loop and let outputs consume retained snapshots while the state chain advances.
- **Chunked state trade-off**: Growing chunk size **16 → 128** cuts boundaries **8×**, but increases chunk-local Gram/solve cost, live snapshot traffic, and conditioning/numerical instability (test correlated/repeated keys and full gate ranges; FP16 inverse/state ≠ BF16/FP32).
- **Square-shape transpose footgun**: `[K, V]` vs `[V, K]` hides behind square dimensions — test with **asymmetric state values** and the next decode/restore consumer.
- **Identity / zero-input trap**: Zero input alone can still decay or mutate state; padded steps must implement the true state identity.
- **Speculation & restore**: Preserve convolution **halo**, positions, page/cache ownership, inactive slots, owner permutations, token snapshots, accepted-prefix commit, and rejected-suffix rollback. Non-speculative decode does **not** qualify speculative callers. Never use a zero-weight fixture as a perf proxy for a nonzero chain.
