---
name: "lean-build-tables"
description: "Layer-1 fast 3-table lookup card auto-extracted from references/handbooks/lean-build-handbook.md."
generated_from: "references/handbooks/lean-build-handbook.md"
skill_ref: "skills/lean-build/SKILL.md"
---

# `lean-build` -- Fast 3-Table Lookup Card (Layer 1)

> Auto-generated from [`../handbooks/lean-build-handbook.md`](../handbooks/lean-build-handbook.md) by `scripts/lean/compile_handbook_tables.py`.
> Read this compact card first during interactive proving; open the Layer-2 handbook only when deep derivations or annexes are needed.

## 1. Goal-Shape -> Tactic / Template

| Goal / Term Shape | Primary Tactic / Law | Template / Notes |
| :--- | :--- | :--- |
| Single edited module `Foo/Bar.lean` | `lake build Foo.Bar` or `lake env lean Foo/Bar.lean` | Compile narrowest target first before full `lake build` |
| Fresh clone of Mathlib-dependent project | `lake exe cache get` -> `lake build` | Never compile Mathlib from source on CI/workstations |
| Library with tactic-time search (`Kernel.certify` / Schreier-Sims) | `precompileModules = true` in `lakefile` | Runs natively during elaboration (`46x`: `S_54` `65s -> 1.4s`, `J_1` timeout -> `28s`) |
| Release / FFI / `precompileModules` verification | Staged downstream consumer link check (`consumer_check.py`) | Fresh project with `path = "../<name>"` building umbrellas, `test_modules`, `Examples/*.lean`, and native FFI exe |

## 2. Intent -> Recipe Phrasebook

| Intent | Recommended Pattern / Tool | Recipe |
| :--- | :--- | :--- |
| Inspect live errors without spawning duplicate `lake serve` | `lean_diagnostics` via `lean-serve-broker` | Attach to singleton broker (`CONV-LEAN-SERVE-SINGLETON`) |
| Recover from stale `.olean` hash mismatch | `lake build <Target>` (or `lake clean` as last resort) | Rebuild upstream `.Defs` module first |
| Speed up slow tactic elaboration running compiled Lean helpers | `precompileModules = true` + `lake build`/`lake lean` | Native shared library replaces interpreter (one-time link cost per downstream user) |
| Catch broken downstream link args, FFI targets, or umbrella exports | Fresh staged consumer (`consumer_check.py`) | Rewrite Hex deps to `../<name>`, drop Hex entries from `lake-manifest.json`, build closure + native exe |

## 3. Error / Bottleneck -> Fix

| Error / Bottleneck | Root Cause | Remediating Fix |
| :--- | :--- | :--- |
| `object file ... of module ... does not exist` | Edited upstream dependency not yet rebuilt | Run `lake build <UpstreamModule>` |
| Multiple `lean --server` processes exhausting RAM | Direct `lake serve` spawned outside broker | Stop stray servers via `lean-serve-broker stop` |
| Tactic elaboration times out or hits `maxHeartbeats` in pure Lean search | Helper library runs in interpreter without shared library | Enable `precompileModules = true` and verify shared libs load under `lake build`/`lake lean` |
| Release builds locally but fails for external consumers or FFI links | Workspace root/cache masks missing link args, exports, or `precompileModules` | Run fresh staged consumer check (`STAGE/consumer` + `STAGE/helper-consumer`) linking a native exe |
