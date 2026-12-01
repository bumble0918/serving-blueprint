---
name: install-pypto-stack
description: Activate the task-selected environment and verify pinned PyPTO compiler and runtime components before model or serving validation.
---

# Install the Selected PyPTO Stack

Use the task's selected PyPTO source, package metadata and environment contract
as the version authority. Resolve their roots and activation mechanism from task
inputs; this skill does not assume a checkout layout or a particular launcher.
Do not take pins from an unrelated local installation. If the required
activation mechanism is missing or ineffective, report the concrete gap rather
than creating or replacing an environment. Install only in the selected
environment, outside the system interpreter and any restricted delivery package.

## Verify environment and source identity

Confirm the PyPTO source revision or package digest matches the task manifest;
when a source distribution contains a separate runtime component, verify that
component against its declared revision as well. Record complete revisions.
Activate the selected environment through its declared mechanism and verify
that the interpreter and package installer resolve inside it. Do not mistake a
previously activated shell environment for an effect of the activation step.
Use that interpreter's `python -m pip` throughout.

Read the complete PTO-ISA revision, PTOAS version and applicable package
digests from the task's version manifest. Missing or malformed pins,
unsupported Python/architecture wheels or unmet source requirements are gaps to
resolve; do not substitute the newest release.

## Install the selected versions

1. From the verified PyPTO root, install `python -m pip install -e ".[dev]"`.
   If stale build state requires a clean rebuild, move the confirmed local build
   directory aside first; preserve user changes and unrelated worktrees.
2. Obtain the task-selected PTO-ISA source outside the delivery package, check
   out or unpack the declared revision and verify its identity. Reuse only a
   matching clean source; use an independent directory instead of overwriting
   mismatched local work. From the PyPTO runtime source selected by the task,
   install:

   ```bash
   PTO_ISA_ROOT=<verified-pto-isa-root> python -m pip install -v .
   ```

   This installs the selected Simpler runtime. Handle stale local runtime build
   directories with the same preservation rule.
3. Select the `PTOAS_VERSION` release from
   the task-approved package source, download the wheel matching the selected
   Python ABI and Linux architecture outside the package, and verify the
   applicable pin digest. If the manifest has no digest, use the package
   source's published digest and record its origin. Install the exact file:

   ```bash
   python -m pip install <verified-ptoas-wheel>
   ```

Do not let pip choose a different compiler/runtime version implicitly.

## Verify the installed stack

In the same environment, import `pypto` and `simpler`, confirm installed PTOAS
matches the selected version, and inspect actual import/install origins. PyPTO
must come from the selected source or package, Simpler from its pinned runtime
source, and PTO-ISA from the recorded revision.

Save environment identity, Python version, component versions/origins, PyPTO and
ISA revisions, wheel name/digest, commands and exit codes in external task
evidence.
An installation or identity failure does not authorize model implementation,
NPU verification or final delivery acceptance under this workflow. The final
package records the verified PyPTO identity wherever the task requires it;
wheels, toolchain sources and installation caches stay external.
