---
name: 011-physical-layout
description: Improve PyPTO kernel transfer efficiency through verified physical layouts, packed records, producer layouts and stride-aware views.
---

# Optimize Physical Layout and Transfer Units

## Use when

Loads reformat weights repeatedly, payload and scales require separate transfers, or tiny/strided accesses waste bandwidth.

## Procedure

1. Write a byte-level map: logical axes, backing layout, dtype/packed element width, stride units, scale placement and alignment. Distinguish element offsets from byte offsets and low-bit storage units.
2. For repeatedly converted weights, compare prepacked NZ storage with the existing ND route. Repack actual fixture/checkpoint bytes, annotate the kernel, and unpack consistently in the golden; changing the type annotation alone is invalid.
3. For cache payload plus scales, compare packed row records and direct producer publication. Update every decode/prefill/gather/TP consumer and preserve independent payload/scale checks.
4. For repeated consumer transforms, compare separate prepack against emitting a private layout from an existing producer. Keep public representation unchanged unless the requested interface permits a migration.
5. Coalesce genuinely contiguous rows/pages into block copies. Retain logical-index to page-table to physical-row mapping for sparse data; adjacent logical pages need not be adjacent physical pages.
6. Preserve parent physical strides in sliced views. Validate legal reshape/reinterpret/transpose on the target revision, especially nonzero partitions and packed scale alignment.
7. Measure layout alone before combining cache policy; either may win independently.

## First experiment: trace an offset through its physical representation

Choose a nonzero row/column slice, record its parent pitch, compact valid width and packed element units, then follow the generated address arithmetic through load, reinterpret and reshape. If a slice has meaningful scale columns followed by padding, compact the valid columns before a dense reshape unless the supported view preserves the parent stride.

For packed FP4 carried in UINT8, distinguish logical nibble count from carrier bytes: two logical values occupy one carrier byte. For native partial-row tiles, check both the operand move pitch and accumulator store pitch. Changing valid rows alone may not select a compact native overload.

If testing NZ plus cache bypass, compare the four controlled arms ND/default, NZ/default, ND/bypass and NZ/bypass at fixed tiling. This distinguishes representation from cache policy.

**Expected signal:** fewer conversions/fragmented transfers with unchanged public bytes, or explicitly permitted layout migration that preserves decoded values and every affected interface. **Counterevidence:** offset-zero-only success, corrupted padded rows, or packing overhead that offsets loads. See [layout and ownership examples](../references/history-lessons.md#physical-layout-strides-and-lane-ownership).

## Build a dynamic transfer ledger before deleting a mailbox

For each steady-state access record source range, destination memory, logical bytes, dynamic iteration count, consumer and completion event from generated code. Static load-site counts alone do not measure runtime transactions or HBM bytes. For duplicate loads, prove the retained value is physically accessible to every reader.

Separate tasks can require a GM mailbox under their current topology. Preserve it unless a supported mixed-core/direct-transfer mechanism replaces its visibility, ownership and completion contract. Do not infer either universal GM necessity or free on-chip access from the terms Cube and Vector. See [the transfer-boundary method](../references/optimization-methodology.md#distinguish-a-transfer-from-a-required-communication-mailbox).

## Correctness and validation

Check exact bytes, row/column orientation, nonzero offsets, page boundaries, odd packed tails, dynamic extents and every caller. Query current backend GM granularity and layout verifier rules; a historical 512-byte recommendation is not a universal legality rule or NZ fractal size.

## Scope and related skills

Layout changes physical representation or transfer shape. Repeated computation is 003 and cache allocation policy is 012. Select related skills through [the index](../index.md). Follow the parent's fixed-input, clean-benchmark protocol in [SKILL.md](../SKILL.md).

## Evidence

S1 M07 and layout cases; S3 performance guide; commits [18242c49](https://github.com/hw-native-sys/pypto-lib/commit/18242c49379d08f57715b1006b4049ff1ef1b7db), [31ed39ac](https://github.com/hw-native-sys/pypto-lib/commit/31ed39ac175c453cdbfcc48bdade045797a27a64) and [b64e8695](https://github.com/hw-native-sys/pypto-lib/commit/b64e8695c2a4609ff99854011ece13d0f4e389f3). See [source identities and commit evidence](../references/sources.md). Historical constants are examples to remeasure on the current target.
