# Profiling, STRACE & Trace Merge Guide

Capture the least intrusive evidence that answers the active question. Keep **clean A/B runs** (profiling OFF) strictly separate from diagnostic captures. Store artifacts in a unique per-invocation directory inside the run's writable artifact location.

## Simpler STRACE Device Wall

Verified on PyPTO `98752784` / Simpler `c1f89ea4` (requires build with `SIMPLER_HOST_STRACE`, chip swimlane level 0). First confirm CLI flags: `python -m simpler_setup.tools.strace_timing --help` (`--rounds-table`, `--tree`).

1. Set **before worker initialization**; redirect native stderr **before** starting the worker or forking rank processes, and keep it open through shutdown so queued records drain:
   ```bash
   export PYPTO_RUNTIME_LOG=timing
   export SIMPLER_DEVICE_STRACE_ENABLE=1
   ```
2. Parse captured raw log with the `simpler_setup` installed alongside the runtime:
   ```bash
   python -m simpler_setup.tools.strace_timing "$run_log" --rounds-table \
     > "$evidence_dir/rounds.txt" 2> "$evidence_dir/rounds-warnings.log"
   python -m simpler_setup.tools.strace_timing "$run_log" --tree \
     > "$evidence_dir/strace-tree.txt" 2> "$evidence_dir/tree-warnings.log"
   ```
3. **Exact span semantics**:
   - `chip.run.runner_run.device_wall` with `clk=dev`: raw `dur` in **ns**, table `Device (us)` in **µs**; covers one device callable including AICPU init/teardown.
   - `chip.run`: **host wall** (includes device waits — never treat as pure CPU or pure device compute).
   - `strace_timing --swimlane`: outputs **host PID/TID lanes only**, **not** AIC/AIV lanes.
4. Match raw spans by `(pid, inv)` and `hid`; in mixed logs `--rounds-table` selects the callable group with the most invocations. Missing/zero device samples = **unavailable** (never zero).
5. **Multi-dispatch L3 aggregation**: On verified PyPTO `98752784` / Simpler `c1f89ea4`, `pypto.runtime.bench.benchmark`'s `device_wall_us` takes **`max` across ranks of each rank's sum of dispatch device walls** — excluding inter-dispatch gaps and rank start skew.

## Chip Swimlane Capture & Conversion

Verified `RunConfig.enable_chip_swimlane` levels:
- `1`: AIC/AIV task start/end
- `2`: + AICPU dispatch/FIN
- `3`: + scheduler phases
- `4`: + orchestrator phases (includes level 3)

Hazards & rules:
- **Two-pass mutable-state hazard**: On verified onboard L3, enabling chip swimlane runs a **dependency pass followed by a timing pass on the same prepared worker** sharing mutable args. Cache/recurrent/speculative state can diverge between passes; use an isolated replay and restore state when needed.
- **Pass matching**: `run_id` may differ between graph and timing passes — match by program, task slot, rank, and `callable_digest`.
- **`dfx_outputs` clobber**: Copy the **entire** `dfx_outputs` tree (`chip_swimlane_records.json`, `deps.json`, dispatch identity, `kernel_config.py`) after each invocation before the next call clears it.
- **Conversion CLI**:
  ```bash
  python -m simpler_setup.tools.swimlane_converter \
    "$dispatch_dir/chip_swimlane_records.json" \
    --deps-json "$dispatch_dir/deps.json" \
    --kernel-config "$kernel_config" \
    --output "$evidence_dir/named-swimlane.json"
  ```
- **Validity**: Check decoded task/lane counts, collector reconciliation, dropped/overflow records, and per-rank clocks. Dropped/overflow captures are qualitative only. Missing rank/task/lane = `unknown`, never `0`. Do not match builds by numeric task ID.

## Early-Staging Envelope & PMU Caveats

For consumer `C` and its direct producers (folding all physical rows):

```text
E = max(producer execution end)
F = max(producer FIN observation)
D = min(consumer dispatch)
S = min(consumer execution start)

S - E = (F - E) + (D - F) + (S - D)
```

- Negative `D - F` indicates **early staging** — do **not** clip to `0` and sum remaining terms as removable overhead.
- Compare `consumer_dispatch + tolerance < ordinary_ready` using **2-clock-tick tolerance** (`2 * 1e6 / f` µs at clock frequency `f`) when supported by the decoder.
- **PMU side effect**: On some runtime revisions, **PMU disables pending/speculative early staging** and higher detail perturbs scheduler hot paths. Match profiling modes when attributing; use profiling-OFF benchmarks for promotion.
- **Counter caveats**: `hit / (hit + miss)` ≠ byte hit rate when counter granularities differ. Scalar cycle probes measure issue unless gated by completion.

## Per-Pass IR Dump

On compatible PyPTO APIs, preserve the full existing config with `dataclasses.replace`:

```python
from dataclasses import replace
from pypto.ir.pass_manager import PassDumpLevel

compiled = kernel.compile(
    *sample_args,
    config=replace(existing_config, dump_passes=PassDumpLevel.EXPLICIT),
)
print(compiled.output_dir)
```

Match passes by **name**, not number (numbering shifts). Inspect both Python-form and textual/native IR; locate the first diff in dtype, stride/layout, allocation, copy, submit, or event sync.

## Host Trace Capture & Merge Invariants

- **Serving trace**: One JSONL fragment per process (`request`, `scheduler`, `worker`, `runtime`, `sampling`, `state`, `output`), merged into `trace.json`.
- **Simpler Host view**: Use `host_monotonic` clock in **µs** with `SIMPLER_DEVICE_STRACE_ENABLE=0` (`device_events == 0`). Never substitute synthetic per-invocation lanes or zero-rebased virtual lanes for raw Host time.
- **Merge checklist**:
  1. Same workload run, both `host_monotonic` in µs, `expected_ranks ⊆ observed_ranks`, overlapping duration windows.
  2. Filter overlapping native Host duration spans; keep only **complete** flow start+end pairs outside the window.
  3. Remap native PIDs to avoid collision with serving PIDs (record original PID in metadata).
  4. Flush/close on normal, exception, cancel, and `SIGTERM`. **Never** fill zeros or silently ignore lost/overflow/missing-rank/parser failures.
- **Non-additivity**: Never sum `worker.run`/Host waits as pure CPU or pure device compute, never sum MTE/Cube/Vector busy counters, never sum parent + child spans, and never sum parallel multi-rank durations into step latency.
- **Stage window vs finish delta**: `stage_window = last_finish - first_dispatch_or_start` vs `finish_delta = curr_finish - prev_finish` (e.g., 20→120 µs after predecessor ending at 100 µs has 100 µs own window, 20 µs finish delta).
- **Throughput**: GEMM useful FLOPs = per-device `2*M*N*K` over `max(end) - min(start)` across all participating rows; exclude padded work.
- **DFX tools**: Prefer `strace_timing`, `critical_path`, `deps_viewer`, `scope_stats`, and `hbg-bind-phases` over ad-hoc hot-path logging. Note: simulator cases must wire real dynamic bounds/indices/both AIV branches; empty traces are invalid.
