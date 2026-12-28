# Serving Blueprint — Agent Guide

**Source precedence**: `target repo latest mainline + actual device/validator outputs` > `this repo's contracts/validators and input_spec.yaml` > `prose docs`. When a doc conflicts with mainline code, follow mainline code.

## Task Routing

- `scenarios/model-incubation/` — generate a standalone serving package or adapt an existing PyPTO model (`standalone_artifact`, default `flexible`).
- `scenarios/model-integration/` — integrate a model directly into `pypto-serving` (`pypto_serving_integrated`; optional `graduation_compare` mode for standalone-vs-integrated graduation equivalence).
- `scenarios/serving-optimization/` — profile and optimize an existing service (`standalone_artifact` or `pypto_serving_integrated`).
- `scenarios/README.md` — 3-scenario admission rule, `compatibility-upgrade` stack-upgrade regression usage, and mapping for historical entries.

Read `TASK_INPUT` and only the target scenario's `input_spec.yaml`, `goal.md` (if present), and `workflow.md`, then load only the validator/reference files needed for the current step. Do not preload `methodology/` or `skills/` by default — `methodology/` is opt-in guided reference context for targeted debugging and optimization, not a hard contract.

## Runnable Validators (Prefer Cheap Checks First)

- Repo self-check (CPU, seconds, requires `pyyaml`): `python3 -m unittest discover -s tests -v`
- No-device preflight (spec basics and explicit read-only diff ACL): `python3 -m validation.preflight --spec ...`
- Serving checks: `validation/serving/run_serving_validation.py` (`--static-only` runs in seconds; runtime probes require the target service; flat `--help` flag checks are enabled for `schema: 1` and opt-in for `schema: 2`)
- Accuracy / clean A/B performance checks: `validation/accuracy/run_accuracy.py`, `validation/performance/compare_performance.py`
- Unified release gate (flexible standalone, integrated, or optional `graduation_compare` targets): `python3 -m validation.release_gate --spec ... --serving ... --output ...`
- Legacy strict 12-file delivery gate: `validation/delivery/validate_delivery.py`
- Negative-boundary ledger (optional JSONL record/query): `python3 -m validation.negative_boundaries {record,query}`

See `validation/<subdir>/README.md` or `--help` for CLI flags. Prefer cheap local checks before expensive multi-device runs.

## Boundaries

- Do not modify frozen inputs (`TASK_INPUT`), reference baselines, datasets, `contracts/`, `scripts/`, or `validation/` to make a check pass.
- Do not skip required checks, weaken thresholds, or report a partial check as full acceptance; bind final evidence to one artifact identity and state unverified boundaries explicitly.
- Do not duplicate `scripts/*.py` in subdirectories or leave broken relative Markdown links (enforced by `tests/test_repo_hygiene.py`).

## Tools & Autonomous Loops

- Use installed `hw-native-sys/pypto-skills` plugins for generic collaboration, environment setup, benchmarking, and profiling; fall back to transitional local `skills/opt-pypto-serving/` if unavailable (until replaced by the `hw-native-sys/pypto-skills` plugin). Follow each target repo's own `AGENTS.md` for repo-internal conventions.
- On compile, accuracy, or performance failures, record the cause and revert or try another hypothesis without waiting for human confirmation. Stop only when the task budget is exhausted or blocked by unrecoverable environment/permission limits, and report verified coverage plus remaining gaps honestly.
