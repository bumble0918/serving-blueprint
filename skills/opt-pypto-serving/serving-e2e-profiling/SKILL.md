---
name: serving-e2e-profiling
description: Correlate PyPTO serving and per-rank Simpler Host STRACE into a shared Perfetto timeline to explain TTFT/TPOT; add device timing or operator diagnostics only when needed.
---

# Serving End-to-End Profiling

Locate latency across requests, scheduling, runtime and actual model execution.
Keep diagnostic collection separate from the clean formal benchmark. A host
wrapper includes device waits; its duration is not pure device computation.

Before capturing a new service, read the serving profile contracts in
domains/pypto-serving-design/profile/README.md,
instrumentation-contract.md, lifecycle.md, correlation-and-identity.md,
host-trace-merge.md, and quality-and-overhead.md. Those documents define the
serving-side event names, identity propagation, bounded session lifecycle,
Host-only merge scope, and evidence quality. This skill supplies the concrete
capture procedure and adapters. The pypto-serving
profile-serving-simpler-swimlane skill supplies runtime-specific launcher,
HTTP control, Simpler converter and merger wiring.

## Default view and optional device detail

| View | Evidence | Meaning |
| --- | --- | --- |
| Default host timeline | Serving/client plus every actual rank's Simpler Host STRACE on host monotonic time | Request/queue/prepare/submit/wait/retire and native bind/run/validate boundaries |
| Optional device-counter view | Actual device start/end counters, frequency and invocation identity | Device whole-graph intervals and gaps in its own clock domain |
| Optional kernel/PMU detail | Proven single-pass task timing, dependencies and supported counters | Operator, memory, communication and dependency diagnosis |

Default host merging does not require a host/device clock calibration. Device
details need their own identity and clock evidence; absence of those details
does not invalidate a complete, honestly scoped host view.

### AICore/AIV chip swimlane

The host view and Simpler `--swimlane` view do not contain per-task AICore or
AIV lanes. Those lanes come from PyPTO `RunConfig.enable_chip_swimlane`, using
the same interface exposed by `pypto-lib` model runners.

| Level | Records |
| --- | --- |
| `0` | Disabled |
| `1` | AICore/AIV per-task start and end times |
| `2` | Level 1 plus AICPU dispatch and finish |
| `3` | Level 2 plus scheduler phase records |
| `4` | Level 3 plus orchestrator phase records |

For a serving adapter, expose a diagnostic-only setting that forwards the
requested level to every `RunConfig` used by the target and drafter programs.
For example, the Qwen serving adapter accepts `PYPTO_CHIP_SWIMLANE=1` and
passes it as `enable_chip_swimlane=1`. The normal serving path keeps this value
at zero.

The resulting artifacts are `dfx_outputs/rank*/d*/chip_swimlane_records.json`
with matching `deps.json` and `merged_swimlane_*.json`. Use the installed
converter with the program's `kernel_config.py` to restore kernel names when a
dispatch identity is unavailable:

```bash
python -m simpler_setup.tools.swimlane_converter \
  "$BUILD/dfx_outputs/rank0/d116/chip_swimlane_records.json" \
  -k "$BUILD/next_levels/model_fwd/kernel_config.py" \
  -o "$EVIDENCE_DIR/model-host-rank0-named.json"
```

Onboard chip swimlane capture runs a dependency pass and a timing pass. A live
KV/GDN/MTP runner is stateful, so use an isolated or restored state for a
formal timing comparison. Treat a live serving capture as diagnostic evidence
and retain the extra latency separately from clean TTFT/TPOT benchmarks.

### Retaining every serving step

PyPTO's prepared L3 worker clears the previous `rank*/d*` DFX directories
before each new dispatch. A final `dfx_outputs` directory therefore contains
only the latest worker call. A multi-token request needs an adapter-side
retention hook that runs synchronously after each `worker.run` returns and
copies the completed program's `output_dir/dfx_outputs` to an immutable path
such as `chip-swimlane/invocation-0000/`, `invocation-0001/`, and so on. Copy
the complete dispatch directory, including `chip_swimlane_records.json`,
`deps.json`, `dispatch_identity*.json`, and `merged_swimlane_*.json`, before
the next `worker.run` can clear it. The hook should be diagnostic-only and
must not change the normal run configuration.

Correlate the saved invocation index with the serving profile's
`runtime.batch`, `scheduler.batch_id`, and `worker.call.run` spans. A fused
Qwen decode call normally produces target, communication, and drafter
dispatch directories per rank. Convert each directory with the matching
`kernel_config.py`, then merge or inspect the per-step traces. Do not treat
the three MTP proposal rounds inside one drafter dispatch as three decode
steps.

## Fix the scope and verify collection capability

Read task inputs, the real launcher and resource rules. Record checkpoint,
source/build, PyPTO/Simpler/PTOAS/CANN, topology and physical allocation, requests,
sampling, effective chunk settings, prefix hits/reuse and MTP. Use only owned
processes and authorized resources. Preserve diagnostic workload identity without
silently expanding the formal case matrix or using a different model.

Inspect the installed runtime's parser, switches, units, capture fields and log
sinks. Some swimlane helpers run a mutable graph twice for graph and timing;
do not use them directly on live KV/GDN/MTP state. Use a proven single-pass
entry or a fully isolated, restored state probe. Device cycles cannot be placed
on a host axis without a supported mapping.

For the pinned Simpler revision, use its native host converter. Verify the
active environment before capture and keep device STRACE disabled for this
host-only view:

```bash
python -m simpler_setup.tools.strace_timing --help
export PYPTO_RUNTIME_LOG=v9
export SIMPLER_DEVICE_STRACE_ENABLE=0
```

The converter's `--swimlane` output preserves real PID/TID lanes and host
monotonic timestamps. Do not substitute `--trace-out`: that mode creates
synthetic per-invocation lanes and is not the serving host view.

The serving-side host profile is mandatory for this procedure. The service must
implement the [explicit profiling feature](../../../diagnostics/pypto-serving-profiling.md)
following the `pypto-serving` reference implementation, and expose its launcher/profile controls. Enable it with an explicit output
path and start the capture only after model initialization and warmup:

```bash
<service-launcher> --profile --profile-output "$EVIDENCE_DIR/serving-profile"
curl -X POST http://127.0.0.1:<PORT>/start_profile
```

Do not replace the serving profile with `/metrics`, access logs or a post-run
metrics-derived approximation. Those are useful counters, but they do not
provide the required request, scheduler, worker and runtime spans.

For a new/repaired adapter, follow
[capture adapters](references/capture-adapters.md) before device allocation.
Exercise the actual launcher/client subprocess, environment, working directory,
dependencies, mapping, web lifecycle, request count and shutdown persistence,
replacing only necessary model/network boundaries for CPU checks. Importing one
function or seeing server readiness does not prove the client sent its load.
Preserve failed tools and repair the affected path; a capture fix is not a model
correctness result or a speedup.

## Correlate and capture

Record `request_id -> batch_id -> invocation_id -> rank/device/task`. Distinguish
draft/target/restore and each request's P/D phase, useful rows, position, slot and
offset in a mixed forward. Capture:

- Request arrival/queue, first/subsequent tokens and SSE writes; separate server
  send from client receipt.
- Admission/scheduling, preparation, actual B and P/D makeup, chunks and prefix
  state work.
- Bind/domain allocation, H2D, submission, completion wait, D2H, sampling,
  detokenization and retirement.
- Every rank's native host run/bind/validate spans with PID/inv/HID identity.
- Serving host-profile request/scheduler/worker/runtime spans with request and
  batch/step identity.
- Optional actual device intervals, never fabricated from host waits.

After the bounded workload has flushed its logs, convert every native log with
the installed Simpler parser. Pass all rank logs from the same run and preserve
the raw inputs:

```bash
python -m simpler_setup.tools.strace_timing \
  "$EVIDENCE_DIR/run.log" "$EVIDENCE_DIR/native-rank-1.log" \
  --swimlane "$EVIDENCE_DIR/simpler-host-swimlane.json"
```

The result is a Chrome/Perfetto JSON source, already in host microseconds. It
must not contain `clk=dev` records for this view. Keep the converter's printed
span counts and any lost-record warnings in the task evidence.

After the workload and worker retirement finish, stop the serving profile and
retain the merged trace:

```bash
curl -X POST http://127.0.0.1:<PORT>/stop_profile
# expected: $EVIDENCE_DIR/serving-profile/trace.json
```

Select representative prefill, decode, mixed and MTP windows from actual calls.
A case named mixed does not prove a mixed batch occurred. Save counters before
and after the window. Missing functional coverage stays a separately labeled
diagnostic, not a new formal performance case.

The generic [trace_recorder.py](scripts/trace_recorder.py) is supplementary for
an external adapter or an allowed source edit; it does not replace the service's
explicit profile feature. Restricted delivery packages must not import this
skill. Persist raw evidence before temporary owners delete it; do not
reconstruct lost logs. Distinguish errors, dropped/overflow events and deliberate
sampling exclusions.

## Merge and analyze

Create the manifest from the [trace contract](references/trace-contract.md) and
[host timeline procedure](references/serving-strace-view.md). The native source
may be the converter's `simpler-host-swimlane.json` (`format: "chrome"`) or a
verified raw host STRACE source (`format: "strace-host"`). Use actual
`role=serving/native`, `rank_map`, worker-ready/allocation evidence and a defined
window. Resolve `SKILL_DIR` to this skill's source or installed directory and
`EVIDENCE_DIR` to a new external evidence directory:

The serving source must be the merged explicit profile from the same capture
window (`serving-profile/trace.json`, `format: "chrome"`, `role: "serving"`).
Combine it with the native swimlane through the harness renderer; do not use a
metrics-derived serving trace as a substitute:

```bash
python "$SKILL_DIR/scripts/render_serving_strace.py" \
  --manifest "$EVIDENCE_DIR/host-sources.json" \
  --output "$EVIDENCE_DIR/serving-strace-swimlane.json"
python "$SKILL_DIR/scripts/trace_tools.py" analyze \
  --trace "$EVIDENCE_DIR/serving-strace-swimlane.json" \
  --output "$EVIDENCE_DIR/host-summary.json" \
  --markdown "$EVIDENCE_DIR/host-summary.md" \
  --require-categories request scheduler worker runtime strace.host
```

The renderer preserves real threads and arbitrary actual rank counts. Explicit
`strace-host` input can project host records from mixed logs while counting
excluded device records; native Chrome output from `--swimlane` is accepted
directly as well. Preserve originals. Check versioned official parser semantics;
virtual PIDs or normalized times are not raw values.

For the default view, `analysis_ready` describes host structure only. Exit 2
means a declared requirement is missing; inspect the summary rather than treating
optional absent device timing as a host failure. Unknown loss counters remain
unknown, not zero. Device enhancements use separate manifests/views until a
supported mapping allows `trace_tools.py merge`.

Device intervals require matching PID/inv/HID, rank, epoch and collector semantics.
Label whole-graph timing as such; kernel/Effective timing stays unknown if not
measured. `runner_run` includes waiting and orchestration/scheduler/build spans
can overlap. Native same-host monotonic records share an axis; independent device
counters do not. Correlate exact calls rather than nearest timestamps or fixed
model-specific invocation numbers.

Use [bottleneck analysis](references/bottleneck-analysis.md) to distinguish
queueing, repeated prefill calls, model work, output transfers, sampling and
retirement. Do not add nested spans or category unions into end-to-end time.
For device mechanisms use [opt-pypto-kernel](../../opt-pypto-kernel/SKILL.md).

## Deliver the scoped evidence

Provide the host swimlane, source manifest, actual rank mapping, selected window,
counts/exclusions, summary and bottleneck rationale. Separately label optional
device timing, calibration and coverage. Preserve commands, identities, raw logs,
correlation, loss counters and the next isolated experiment outside the service
package. Record covered/missing layers in the task log. Diagnostic structure,
formal performance, CPU tool checks and hypotheses remain distinct.

## Provenance

The source procedures combine serving verbose spans with per-rank Simpler Host
STRACE workflows. Any model, rank layout, workload, cache switch, API or source
location from an example is task-specific and is not a default for this skill.
