---
name: "lean-verification-gate-tables"
description: "Layer-1 fast 3-table lookup card auto-extracted from references/handbooks/lean-verification-gate-handbook.md."
generated_from: "references/handbooks/lean-verification-gate-handbook.md"
skill_ref: "skills/lean-verification-gate/SKILL.md"
---

# `lean-verification-gate` -- Fast 3-Table Lookup Card (Layer 1)

> Auto-generated from [`../handbooks/lean-verification-gate-handbook.md`](../handbooks/lean-verification-gate-handbook.md) by `scripts/lean/compile_handbook_tables.py`.
> Read this compact card first during interactive proving; open the Layer-2 handbook only when deep derivations or annexes are needed.

## 1. Goal-Shape -> Tactic / Template

| Goal / Term Shape | Primary Tactic / Law | Template / Notes |
| :--- | :--- | :--- |
| Exported theorem `theorem foo ...` before merge | `lean_axiom_closure` | Verify closure subset of `[propext, Classical.choice, Quot.sound]` |
| Module after `sorry` removal | `lake build <Module>` (cold replay) | Ensure `.olean` cache does not hide unchecked terms |
| File missing `set_option autoImplicit false` | Static enforcement lint | Add `set_option autoImplicit false` immediately after `import` |
| Standalone paper supplement `.tar.gz` | `scripts/lean/cold_kernel_replay.lean` | Replay 100% of slice `.olean` constants via `Lean.Kernel.Environment.replay` |
| Kernel-reducible defs under Lean 4 `module` system | `ModuleBoundaryTests.lean` (`decide +kernel` / `rfl`) | Exercise in a separate importing module to catch missing `@[expose]` (`HexBasic.ModuleBoundaryTests`) |
| Certificate-backed tactic emitting quoted proof `Expr` | Smart-constructor reifier + `mkAuxTheorem` + body audit | `Eq.refl true` slots, `debug.skipKernelTC := false`, `Except Error` split, no producer leaks |
| `import all <SealedModule>` in any project `.lean` file | `SEALED_IMPORT_ALL_ALLOWLIST` (`scripts/check_dag.py`) | Scan all non-`.lake` files (incl. `conformance/`, `bench/`); exact reviewed `Path`s only, never suffix/dir wildcards |
| Lean source with `s!"...{...}..."`, `r#"..."#`, or `'\"'` | Lexer-aware `code_only` + `interpolation_end` (`check_named_admissions.py`) | Scan `!"..."` spans before masking; catch `admitGoal`, `constant\b(?!\s*:)`, `(?<!\.)\bstop\b(?!\s*:=)` |
| Compiled Lean verification / bench executables in CI | `check_bench_verify_budget.sh` (subshell panic guard + direct binary) | `LEAN_ABORT_ON_PANIC=1` on audited bins; `.lake/build/bin/<exe>` in GHA; `30s` warn / `600s` cap / `BENCH_VERIFY_WARN_ONLY=1` |
| `@[csimp]`-accelerated entry points after `lake build` | Post-build C-IR audit (`check_rank_compiler.py`) | Scan `.lake/build/ir/*.c` `LEAN_EXPORT` caller bodies; assert `ref_calls == 0` and `impl_calls >= min_impl_calls` |
| Added/changed `setup_benchmark` since `merge-base` | Diff-scoped cost-model lint (`check_phase4.py`) | Require adjacent `--` or `/- ... -/` derivation comment (`--all` for full tree); skip `-` lines after `+++ b/` |
| `setup_fixed_benchmark` wrapping persistent comparator calls | Transitive warmup lint (`check_persistent_flint_warmup.py`) | Trace `def`/`abbrev` callers of `Flint.runOp`, `requestNtlLineWithRetry`, `carrierLine`, `rankRequest`; enforce `warmupFirstIter := true` |

## 2. Intent -> Recipe Phrasebook

| Intent | Recommended Pattern / Tool | Recipe |
| :--- | :--- | :--- |
| Lock down transitive axioms across corpus | `lean_axiom_closure` + `#print axioms` | Fail CI on `sorryAx`, custom `axiom`, or unapproved `Lean.ofReduceBool` |
| Verify proofs survive fresh kernel check | `scripts/lean/replay_verify.sh` (`R1`--`R3`) | Cold `lake build` + `axiom_audit.py` + `Lean.Kernel.Environment.replay` |
| Gate joint LaTeX paper + Lean supplement | `scripts/lean/paper_supplement_audit.py --strict` | Verify 0 `@[deprecated]` shims, 0 misnomers, `.bib` parity, and `INV-001` Unicode |
| Verify `@[expose]` across Lean 4 `module` boundaries | `ModuleBoundaryTests.lean` | Run `decide +kernel` / `rfl` in a separate importing module (`HexBasic.ModuleBoundaryTests`) |
| Audit certificate-tactic output & error budgets | `HexBerlekamp.CertificateSyntax` + `HexBareiss.Kernel` + `HexRCF` | Smart-constructor `Eq.refl true` reification, synchronous `mkAuxTheorem`, `.exhausted`/`.malformed`/`.rejected` split, producer-exclusion body scan |
| Gate `import all` access to sealed module internals | `check_sealed_import_all` (`scripts/check_dag.py`) | Match `(public/private/meta) import all` across every `.lean` file against exact-path `SEALED_IMPORT_ALL_ALLOWLIST` (`frozenset()` for closed modules) |
| Prevent admission bypass in interpolated strings or lexer drift | `code_only` + `ADMISSION` (`check_named_admissions.py`) | Track `{...}`/nested strings in `!"..."` before masking (`(?i)sorry|admit|\bstop\b|\baxiom\b`); mask `r#"..."#` & `'\"'`; scan `admitGoal`, `constant`, `stop` |
| Fail on runtime `panic!` fallback & bound CI smoke wallclock | `check_bench_verify_budget.sh` | Export `LEAN_ABORT_ON_PANIC=1` in per-exe subshell (`hexnumberfield_bench`, `hexrealalgebraic_bench`); run `.lake/build/bin/<exe>` in GHA (`30s` warn, `600s` cap, `BENCH_VERIFY_WARN_ONLY=1` rollout) |
| Audit that `@[csimp]` replacements survive into compiled C IR | `check_rank_compiler.py` (`hex-dev-full/scripts/ci/check_rank_compiler.py`) | After `lake build`, slice `.lake/build/ir/*.c` `LEAN_EXPORT` caller bodies to next `\nLEAN_EXPORT `; assert `ref_calls == 0`, `impl_calls >= min_impl_calls`, and fail if caller missing |
| Enforce complexity derivations on changed benchmarks | `hex-dev-full/scripts/check_phase4.py` | Diff against `merge-base` (`--all` for full scan); skip all `-` lines after `+++ b/` so deleted `--- ...` comments never shift line counts |
| Prevent wrapper adapters from skewing persistent comparator timings | `hex-dev-full/scripts/check_persistent_flint_warmup.py` | Walk transitive `def`/`abbrev` edges to `setup_fixed_benchmark` and require `warmupFirstIter := true` |

## 3. Error / Bottleneck -> Fix

| Error / Bottleneck | Root Cause | Remediating Fix |
| :--- | :--- | :--- |
| `depends on axiom sorryAx` | Unfinished subgoal or upstream `sorry` import | Locate culprit via `lean_axiom_closure` and route to `@lean-proof` |
| `depends on axiom Lean.ofReduceBool` | `native_decide` or `bv_decide` used in strict kernel lane | Replace with `kernel_decide` (`rfl | decide +kernel | omega`) |
| Green axiom gate missed renamed or newly added theorems | Stale generated `#print axioms` probe script (`GT-21`) | Run `python3 scripts/lean/axiom_audit.py --generate-script` and quote scanned counts |
| Verdict cites external checker (`nanoda_lib`) that never ran | Unexecuted boilerplate or wrong-OS binary | Cite only tools physically executed (`Lean.Kernel.Environment.replay`) and quote coverage gaps |
| Same-module `decide +kernel` passes, downstream importer fails | Missing `@[expose]` under Lean 4 `module` system | Add separate importing `ModuleBoundaryTests.lean` exercising `decide +kernel` / `rfl` (`HexBasic.ModuleBoundaryTests`) |
| Certificate tactic hides bypass, conflates errors, or leaks producer | `debug.skipKernelTC` left on, flat `Except String`, or unquoted helper in body | Disable `debug.skipKernelTC`/`Elab.async`, check fresh `mkAuxTheorem`, split `.exhausted`/`.malformed`/`.rejected`, scan `getUsedConstants` for producers |
| Bench, conformance, or downstream file uses `import all` on sealed module | Directory/owner-scoped DAG check skipped unowned roots or allowed wildcard prefixes | Enforce `SEALED_IMPORT_ALL_ALLOWLIST` across all non-`.lake` `.lean` files with exact reviewed `Path`s only (`scripts/check_dag.py`) |
| Admission hidden in `s!"...{sorry}..."` or scanner misses `admitGoal`/`constant`/`stop` | Naive quote masking erased interpolated terms or desynced on `r#"..."#`/`'\"'` | Scan `!"..."` spans with `interpolation_end` before masking; handle `r#"..."#` & `'\"'`; extend `ADMISSION` (`check_named_admissions.py`) |
| `verify` exits `0` after runtime `panic!`, or CI smoke exceeds timeout | Lean returns panic fallback by default; `lake exe` spends budget on Lake replay checks | Scope `LEAN_ABORT_ON_PANIC=1` per audited exe in a subshell; invoke `.lake/build/bin/<exe>` in GHA with `30s` warn / `600s` cap (`BENCH_VERIFY_WARN_ONLY=1` for telemetry rollout) |
| Compiled entry point calls slow reference reducer despite umbrella import of `Impl` | Silent `@[csimp]` visibility drop leaves reference call in `.lake/build/ir/*.c`; source import checks miss it | Run post-build C-IR audit (`check_rank_compiler.py`) asserting `ref_calls == 0` and `impl_calls >= min_impl_calls` inside `LEAN_EXPORT` caller bodies; fail on missing caller def |
| `check_phase4.py` flags wrong line or misses undocumented `setup_benchmark` | Deleted Lean comment (`--- ...`) in `git diff --unified=0` parsed as header, shifting line numbers | Skip all `-` lines unconditionally after `+++ b/` and require adjacent `--` or `/- ... -/` derivation comment (`--all` for full tree) |
| Timed batch absorbs persistent FLINT/NTL startup latency | Adapter wrapper hid comparator call from direct-site lint; `warmupFirstIter := true` omitted | Run transitive `def`/`abbrev` warmup lint (`check_persistent_flint_warmup.py`) from driver calls to `setup_fixed_benchmark` |
