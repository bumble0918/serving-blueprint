---
name: ring-heap-scope-stats
description: Capture and analyze Simpler scope_stats DFX to measure true per-ring heap peaks and calibrate PyPTO serving ring_heap sizes to reclaim HBM for KV cache.
---

# Ring Heap Analysis with Simpler `scope_stats` DFX

Use this procedure to measure actual per-scope device heap usage across Simpler's
4-level ring arena (`[ring0, ring1, ring2, ring3]`), eliminate stale or
double-counted bounds in `_resource_policy()`, and reclaim wasted HBM into the
KV cache pool without risking ring wrap-around OOM.

Keep `scope_stats` collection strictly separate from clean performance runs.

---

## 1. Key Constraints to Know First

1. **Power-of-2 ring requirement:** `RunConfig._validate_ring_overrides()`
   requires every `ring_heap` entry to be a power of 2 (`>= 1024`; serving
   policy typically floors at `256 MiB`). Exceeding a power-of-2 boundary by
   even a few MiB (e.g., `4.10 GiB`) doubles the allocation (`4 → 8 GiB`).
2. **Dispatch-only DFX flag:** `RunConfig.enable_scope_stats=True` is a
   runtime-only option — it does **not** change compiled IR or invalidate the
   JIT cache.
3. **Diagnostic DFX buffer overhead:** Enabling `scope_stats` reserves ~15–20
   MiB of device memory. If memory admission is already tight, temporarily lower
   `PYPTO_NATIVE_FUTURE_MARGIN_BYTES` (e.g., `268435456`) for the diagnostic
   capture instead of changing `pool_blocks` (which would change the compiled
   `key_pool` tensor shape and trigger recompilation).
4. **Per-dispatch retention:** Each prepared L3 submission writes to its own
   `dfx_outputs/session-<worker UUID>/run-<dispatch ID>/rank*/d*/scope_stats/scope_stats.jsonl`
   (accessible via `handle.capture_directory`), so every prefill and decode
   dispatch in a multi-step run is retained for peak analysis.

---

## 2. Wire the Opt-In `PYPTO_SCOPE_STATS` Toggle

In the serving runtime's `RunConfig` construction (e.g., `serving/runtime.py`),
forward an opt-in environment variable while keeping the default `False`:

```python
scope_stats = bool(int(os.environ.get("PYPTO_SCOPE_STATS", "0")))
self.runconfig = RunConfig(
    platform="a2a3",
    distributed_config=DistributedConfig(device_ids=list(config.devices), num_sub_workers=0),
    ring_heap=tuple(self.resource_policy["ring_heap_bytes"]),
    enable_chip_swimlane=chip_swimlane,
    enable_scope_stats=scope_stats,
)
```

---

## 3. Capture the True Worst-Case Peak

1. Launch the server with `PYPTO_SCOPE_STATS=1` and the target
   `--max-num-batched-tokens` and `--long-prefill-token-threshold`.
2. Send concurrent prompts so that `num_prompts × prompt_tokens` reaches
   `max_num_batched_tokens`, and include multi-token decode so prefill, decode,
   and drafter dispatches (`drafter_mtp3_fwd`, `seed_drafter_mixed_cache`) are
   all captured in one run — auxiliary dispatches can dominate a different ring
   such as `ring2`.
3. Fetch `/metrics` to record the exact `allocated_rows` / `actual_rows` of the
   peak invocation so you can normalize per-row usage accurately.

---

## 4. Parse `scope_stats.jsonl`

`scope_stats.jsonl` files are written under
`<build_output>/run-*/dfx_outputs/session-*/run-*/rank*/d*/scope_stats/scope_stats.jsonl`.
Line 0 is a JSON header containing `heap_max`, `task_window_max`,
`dep_pool_max`, and `tensormap_max`; subsequent lines are scope `begin`/`end`
events with `ring`, `depth`, `site`, `heap_start`, `heap_end`, etc.

Run the following script to summarize per-ring peaks across all captured
dispatches and report the global high-water mark per ring:

```python
import glob, json, os

root = os.path.join(
    os.environ.get("PYPTO_SERVING_CACHE_DIR", "."),
    "build/build_output",
)
files = sorted(
    glob.glob(os.path.join(root, "**/rank0/d*/scope_stats/scope_stats.jsonl"), recursive=True),
    key=os.path.getmtime,
    reverse=True,
)

global_peaks = {}
for path in files[:20]:
    peaks, tw_peaks, dp_peaks, sites = {}, {}, {}, {}
    header = None
    with open(path) as f:
        for i, line in enumerate(f):
            if not line.strip():
                continue
            r = json.loads(line)
            if i == 0 and "heap_max" in r:
                header = r
                continue
            ring = r.get("ring")
            if ring is None:
                continue
            cap = header["heap_max"][ring]
            hs, he = r.get("heap_start", 0), r.get("heap_end", 0)
            used = he - hs if he >= hs else (cap - hs + he)
            if used > peaks.get(ring, -1):
                peaks[ring] = used
                sites[ring] = (r.get("site"), r.get("depth"), r.get("phase"))
            tw = r.get("task_window_end", 0) - r.get("task_window_start", 0)
            if tw < 0:
                tw += header["task_window_max"][ring]
            tw_peaks[ring] = max(tw_peaks.get(ring, 0), tw)
            dp = r.get("dep_pool_end", 0) - r.get("dep_pool_start", 0)
            if dp < 0:
                dp += header["dep_pool_max"][ring]
            dp_peaks[ring] = max(dp_peaks.get(ring, 0), dp)

    rel = os.path.relpath(path, root)
    print(f"\n=== {rel} (records={header.get('total', 0)}) ===")
    for ring in sorted(peaks):
        cap = header["heap_max"][ring]
        site, depth, phase = sites[ring]
        print(
            f"  ring{ring}: peak={peaks[ring]:>12,} B ({peaks[ring]/(1024**3):.3f} GiB)"
            f" / {cap/(1024**3):.2f} GiB ({peaks[ring]/cap*100:.1f}%)"
            f" | tw={tw_peaks[ring]} | dp={dp_peaks[ring]} | {site} d={depth} ({phase})"
        )
        if peaks[ring] > global_peaks.get(ring, (-1,))[0]:
            global_peaks[ring] = (peaks[ring], cap, site, rel)

print("\n=== GLOBAL RING PEAKS ===")
for ring in sorted(global_peaks):
    used, cap, site, rel = global_peaks[ring]
    print(f"  ring{ring}: {used/(1024**3):.3f} / {cap/(1024**3):.2f} GiB ({used/cap*100:.1f}%) | {site} | {rel}")
```

---

## 5. Calibrate `_resource_policy()` & Reclaim KV Cache

1. **Scale row-proportional rings:** For each ring whose usage scales with
   `rows` (typically `ring1` and `ring2`), compute
   `bytes_per_row = peak_bytes / allocated_rows` and scale to
   `max_num_batched_tokens`.
2. **Keep fixed-window rings unscaled:** Inner rings that hold fixed chunk
   windows (e.g., `ring3` holding a fixed 4096-token GDN varlen prefill window)
   do not shrink with smaller `rows` and do not grow past the window size.
3. **Audit stale or double-counted terms in `_resource_policy()`:**
   - Workspaces moved into nested `with pl.scope():` blocks belong to inner
     rings (`ring2`/`ring3`), not `ring1`.
   - Separate program dispatches (e.g., `seed_drafter_mixed_cache` vs
     `decode_target_and_draft`) are not live concurrently on `ring1` — take
     `max(...)`, not `+`.
4. **Preserve headroom:** Leave at least 20–30% margin below each power-of-2
   ring cap.
5. **Convert ring savings into `pool_blocks`:** Before `compile_programs()`,
   add `max(0, baseline_ring_bytes - sum(ring_heap_bytes)) // kv_block_bytes`
   to `self.pool_blocks`.
6. **Clean verification:** Turn `PYPTO_SCOPE_STATS=0`, restore default
   `PYPTO_NATIVE_FUTURE_MARGIN_BYTES`, and verify memory admission + EN/ZH
   correctness at the full `max_num_batched_tokens`.

---

## 6. Reference Case: Qwen3.8-27B TP2 (Ascend A3, `max_num_batched_tokens=16384`)

Measured on an `allocated_rows = 14,144` prefill step (`bucket=16`) +
`seed_drafter_mixed_cache` dispatch:

| Ring | Old Cap | Measured (`14,144` rows) | Scaled (`16,384` rows) | Calibrated Cap | Saved |
|---|---:|---:|---:|---:|---:|
| `ring0` | 0.25 GiB | `0 B` (`12.9 MiB` decode) | ~0.013 GiB | **0.25 GiB** | 0 |
| `ring1` (`target`) | 8.00 GiB | `2.581 GiB` (`195.9 KB/row`) | `2.989 GiB` | **4.00 GiB** | **-4.00 GiB** |
| `ring2` (`target` / `seed_drafter`) | 2.00 GiB | `0.031` / `0.540 GiB` | `0.625 GiB` | **1.00 GiB** | **-1.00 GiB** |
| `ring3` (GDN 4096-tok window) | 0.50 GiB | `0.479 GiB` (fixed) | `0.479 GiB` | **0.50 GiB** | 0 |
| **Total** | **10.75 GiB** | — | — | **5.75 GiB** | **-5.00 GiB** |

Removing the obsolete `gdn_c16_declared_workspace` (+304 MiB, moved to `ring3`)
and non-concurrent `draft_gather_workspace` (+168 MiB, separate dispatch)
lowered `root_bound` from `4.103 GiB → 3.707 GiB` and `layer` from
`1.887 GiB → 0.840 GiB`, reclaiming **5.00 GiB/rank** (+1,204 KV blocks →
`5,008` total blocks / 641k tokens at `--max-num-batched-tokens 16384`).
