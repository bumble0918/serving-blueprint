# PyPTO / Simpler Runtime & Async Dispatch Invariants

Static review anchors (checkout identities only — **not** a certified co-installed deployment tuple):
- PyPTO: `15b212fcb69fc5133a2b288fc2f07637653c1daa` (`python/pypto/runtime/distributed_runner.py`)
- Simpler: `31f9e72ee6832cd198b77df18c1c305e7fd83676` (`python/simpler/worker.py`)
- `pypto-serving`: `61b350e01a57afe9aea4a15af648f3a09f170049` (`pypto_serving/model/common/runner/l3_dispatch.py`)

Always re-verify runtime signatures and behavior against the actual installed checkout before relying on version-bound behavior.

## Dispatch API Surface Comparison

| Object | Submit → Handle / Wait | Observed Constraints |
| --- | --- | --- |
| PyPTO `DistributedWorker` | `submit(compiled, *args, config=...)` → `DistributedRunHandle`; `handle.result()` | **`done` is a property**, not a method; **2-frame metadata** with bounded reuse; **two-pass capture degrades to synchronous** |
| Simpler native `Worker` | `submit(callable, args=..., config=...)` → `RunHandle`; `handle.wait()` | **Graph build is synchronous**; admission can block; device graphs may continue running sequentially |
| Serving internal wrapper | `_submit_l3` → `PendingL3Dispatch`; `pending.wait()` | Internal API; calls underlying `result()` then reclaims transient uploads (does **not** prove external request leases are released) |

## Concurrency & Deadlock Footguns

- **3rd `submit` can block**: PyPTO frame count is **not** the same knob as Simpler pipeline control. When admission is full, the **3rd `submit`** can block. Never design a loop that relies on a subsequent Python callback executing to unblock an earlier wait — that deadlocks.
- **`asyncio` event loop**: Never call blocking `handle.result()` directly on an `asyncio` event loop. Use a single bounded executor/reclaim thread (never spawn unbounded threads per token).
- **Start single-in-flight**: Keep one device graph in flight first while overlapping independent Host work (`prepare_independent_metadata()` → `pending.result()` → `consume_and_bind_token_dependent_fields()`). Multi-frame requires proving ABI, slot count, pending/launch depth, and memory budget agree.

## Completion, Timeout & Failure Semantics

- **`timeout` ≠ cancel**: On timeout, do **not** free in-flight buffers. Retain handle, references, and capacity reservation until completion or fault isolation drains the worker.
- **`done` can be a failure terminal state**: Always call `handle.result()` / `handle.wait()` to observe errors.
- **Simpler native `done` caveat**: `done` does **not** prove post-fence cleanup publication.
- **`submit` exceptions**: May occur after partial prepare/submit; never use an unconditional `finally: free()`. Only release when the interface proves the task was rejected or fully drained.
- **Uncertain cleanup/completion**: Quarantine the affected lease, write range, and worker until drained; never return ambiguous pages/slots to the pool.
- **Shutdown order**: Stop new submissions → drain accepted tasks & result consumers → reclaim transient/resident resources → close worker and clear stale handle caches (each in-flight record released exactly once).

## Shared Memory, Buffers & Ownership

| Resource | Owner | Safe Mutate / Release Boundary |
| --- | --- | --- |
| Shared Host input & metadata | Step lease | After all reads in this step complete — **never** immediately upon `submit()` return |
| Device transient uploads | Pending / lease | After completion protocol confirms safe release |
| Shared Host output & sampling | Step + consumers | Read after completion publication; reuse after last consumer finishes |
| Request KV / state / slot | Request + in-flight lease | After logical cancel **and** all in-flight accesses drain |
| Worker & compiled programs | Service | After all related pending handles retire |

- **Forked L3 shared Host memory**: Per `buffer_set.py`, **all frames must be pre-allocated BEFORE worker `fork()`** and reused across steps. Allocating new shared tensors between `submit()` calls is **not** guaranteed readable by forked workers.
- **`StaticDeviceTensor` cache footgun**: The serving static mirror key does **not** track content version. Mutating CPU memory in place does **not** auto-upload; dynamic inputs must never be marked static without explicit update/visibility.
- **2-slot ownership rule**: `step_id % 2` matching an old slot ID does **not** grant write ownership. You must wait until old task completion + output read + slot release finish.
- **Cache invalidation**: Clear cached `TaskArgs`/parameter tuples on cache pool resize, buffer reallocation, or worker rebuild; free old storage only after every rank's last access completes.
- **Init order for L3 `DistributedWorker`**: Bind callable set & topology (rank order, device IDs, shard map) → pre-allocate forked shared Host buffers → start worker → upload weights / allocate device caches → verify one real forward ABI before reporting ready and cache capacity.
