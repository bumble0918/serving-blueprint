---
name: opt-pypto-serving
description: Diagnose and optimize PyPTO serving latency and throughput across scheduling, dispatch, and the Host and device paths. Prepare the pinned stack, profile and benchmark serving endpoints, and evaluate dataset accuracy under the task's contract.
---

# Optimize PyPTO Serving

Use the task's model, topology, workload, quality gates and performance target.
This collection supplies focused procedures; it does not define a new dataset,
device allocation, benchmark matrix or optimization stopping condition.

## Choose the relevant procedure

| Need | Skill |
| --- | --- |
| Install and verify CANN Toolkit, device-specific Ops and NNAL | [install-cann](install-cann/SKILL.md) |
| Install and verify the task-selected compiler/runtime stack | [install-pypto-stack](install-pypto-stack/SKILL.md) |
| Measure online TTFT, TPOT and throughput, or a vLLM offline engine | [vllm-bench-perf](vllm-bench-perf/SKILL.md) |
| Locate serving, runtime and device costs with correlated traces | [serving-e2e-profiling](serving-e2e-profiling/SKILL.md) |
| Choose and verify a serving-side optimization from the request timeline | [Serving-side optimization](references/serving-side-optimization.md) |
| Measure per-ring heap peaks with Simpler `scope_stats` DFX and calibrate `ring_heap` | [ring-heap-scope-stats](ring-heap-scope-stats/SKILL.md) |
| Capture vLLM-Ascend service-framework and operator timing in one MS trace | [vllm-ascend-e2e-profiling](vllm-ascend-e2e-profiling/SKILL.md) |
| Evaluate a model endpoint with AISBench and inspect accuracy failures | [ais-bench-eval](ais-bench-eval/SKILL.md) |

For service architecture, state ownership, batching, caching and delivery, use
[serving invariants and checklist](../../methodology/serving-patterns/validation-and-profile-checklist.md). For an evidenced
operator bottleneck, use [guided kernel methodology](../../methodology/SKILL.md).

Read the procedure needed for the current stage. Reuse valid installation,
measurement and correctness evidence when its dependencies and coverage still
match. The task determines when performance and accuracy run; for a task that
places dataset evaluation after performance acceptance, keep that order.

Keep clean performance measurements separate from diagnostic profiling.
Compilation, a healthy HTTP endpoint, short generation, a partial dataset and
a complete accuracy result establish different facts. Preserve source/build,
checkpoint, environment, request and timing identities with the actual results.
Record model-specific settings and measured outcomes in the task evidence;
record failed optimization hypotheses in the negative-boundary ledger
(`python3 -m validation.negative_boundaries record`).

Use only authorized resources and the environment's real job-launch rules.
Keep weights, environments, caches and raw evidence outside restricted delivery
packages. These skills do not grant permission to change frozen inputs,
verification thresholds, shared installations or external publication targets.
