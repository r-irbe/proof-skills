---
name: lean-verification-gate-handbook
description: Unified reference handbook for @lean-verification-gate (CI enforcement,
  3-axiom closure lockdown, and cold kernel replay).
extracted_from: skills/lean-verification-gate/SKILL.md
---

## Imported claim checks

1. Pin the claim source, submission revision, toolchain and dependency manifest.
   Identify every required declaration and the exact reference proposition.
2. Use a comparator with an isolated reference environment. For a small
   definitional-equality check, create a bridge of the form
   `theorem aligned : Reference.Statement := Submission.result`. Keep reference
   proof placeholders out of the submitted proof's dependencies. Record any
   additional mathematical assumptions introduced by an adapter.
3. Replay under the pinned environment and audit the transitive axiom closure of
   each submitted declaration or final bridge against the applicable allowlist.
   A matching type can still depend on an oracle. Zero local placeholders and a
   successful build provide separate evidence from the axiom check.
4. Bind the statement match, replay and axiom results to the same target and
   input revision. Record coverage and mark each skipped or unavailable check
   explicitly. When using a separate certificate checker, require its documented
   success result and bind its input proof to the checked problem instance.

Test the boundary with three cases. An exact, axiom-clean proof should pass. An
axiom-clean proof of a weaker proposition should fail the statement check. An
exact-type proof delegating to an unapproved axiom should fail the closure check.

When extracting a buildable slice, keep a manifest of byte-identical upstream
files and list any new wrapper or build glue separately. A Lake import graph
can omit support needed by command elaboration. Carry over native plugin roots,
precompiled libraries, and linked objects backing imported `#guard` or `#eval`
commands. Record these build dependencies separately from the axioms in the
kernel closure. Exercise input-bound certificate checkers with both a matching
subject and an accepted certificate presented for a different subject.

## Cross-Module Reducibility & Certificate-Tactic Gates

1. **Cross-module `ModuleBoundaryTests.lean` reducibility gate (`HexBasic.ModuleBoundaryTests`).**
   Under Lean 4's `module` system, a definition's body remains visible inside its
   defining module even without `@[expose]`, so same-module `decide` / `rfl` tests
   pass regardless of whether downstream callers can reduce the constant.
   - Maintain a dedicated *separate importing* test module (`ModuleBoundaryTests.lean`)
     that runs `decide`, `decide +kernel`, and `rfl` against every kernel-reducible
     helper, container operation, and `DecidableEq` instance exposed across module
     boundaries (e.g., `Array.map'`, `Array`/`Vector` equality, `ofFn'`, `zipWith'`,
     `ExtTreeMap.foldl₂` / `mergeWith?`).
   - Treat cross-module reduction failure as a hard blocker indicating a missing
     `@[expose]` (or an unexposed transitive callee).

2. **Certificate reification & producer-exclusion body audit
   (`HexBerlekamp.CertificateSyntax`, `HexBareiss.Kernel`, `HexRCF`).**
   Certificate-backed tactics must verify reified proof terms strictly through the
   kernel while keeping resource limits, malformed inputs, and producer code isolated:
   - **Smart-constructor `Expr` reification (`HexBerlekamp.CertificateSyntax`).**
     Rebuild every certificate layer via public smart constructors
     (`Hex.ZMod64.ofNat`, `Hex.FpPoly.ofCoeffs`, `boundsOfDecide`) instead of raw
     structure literals, filling every `_ = true` / `_ = false` proof slot with
     literal `Eq.refl true` (`reflTrue`) / `Eq.refl false` (`reflFalse`) so the
     kernel checks all obligations by reduction alone with zero reliance on
     elaborator-side evaluation.
   - **Synchronous kernel check with bypass disabled (`HexRCF.Tactic`).**
     Clear both `debug.skipKernelTC` and `Elab.async`
     (`debug.skipKernelTC.set (Elab.async.set opts false) false`) when checking a
     candidate proof; reject unresolved metavariables (`hasMVar`), check goal
     agreement (`withNewMCtxDepth <| isDefEq`), verify `(← getEnv).hasUnsafe` is
     false, run `checkAxioms` before and after
     `mkAuxTheorem target proof (zetaDelta := true) (cache := false)`, and confirm
     via `withoutExporting <| getConstInfo` that the resulting head constant is a
     `.thmInfo`.
   - **Structured `Except Error` budget separation (`HexBareiss.Kernel`).**
     Distinguish resource declines, malformed inputs, and failed verification in a
     typed error sum (`DetWitness.Error`: `.exhausted budget count limit` vs
     `.malformed dimension` vs `.rejected`), and pair the validator with a
     soundness theorem (`detWitnessBudgeted_check`) proving `.ok w` guarantees
     `check w = true`. Similarly, distinguish malformed nested evidence from valid
     refutation in three-valued replays (`HexRCF.Certificate.replay? : Option Bool`,
     where `none` = malformed and `some false` = rejected).
   - **Producer-exclusion body audit.**
     Walk the quoted proof term and any generated auxiliary theorem bodies
     (`proof.getUsedConstants` / transitive closure scan) to verify that no
     search or certificate-producer declarations (elimination producers, untrusted
     elaborator helpers, or oracle stubs) leak into the final proof object; only
     the checker, smart constructors, and soundness lemmas may appear.

3. **Sealed `import all` exact-path allowlist gate (`scripts/check_dag.py`).**
   Under Lean 4's `module` system, private constructors and definition bodies form
   an ordinary/public-import API boundary. `import all` is a deliberate
   trusted-internals escape hatch that bypasses that boundary, so CI must gate it
   explicitly:
   - Maintain a `SEALED_IMPORT_ALL_ALLOWLIST: dict[str, frozenset[Path]]` mapping
     each sealed module name to the exact reviewed repo-relative file paths
     permitted to `import all` it (use `frozenset()` for completely sealed modules
     such as `HexInterval.Executable` or `HexRealClosureTheory.NumberFieldTower`,
     and single reviewed entries such as `HexIntFactor.EcmStage2` ->
     `bench/HexPrimality/EcmDiagnostics/EcmPreparation.lean`).
   - Never use suffix, glob, or directory-prefix conventions as allowlist rules;
     require exact reviewed file paths only.
   - Scan **every** project `.lean` file (skipping `.lake`), including roots like
     `conformance/` and `bench/` that have no library DAG owner, stripping `--`
     comments before matching `(?:(?:public|private|meta)\s+)*import\s+all\s+`.
   - Reject any `import all <Module>` whose relative path is absent from
     `SEALED_IMPORT_ALL_ALLOWLIST[<Module>]`.

4. **Interpolated-string admission bypass & lexer-aware scan
   (`hex-dev-full/scripts/ci/check_named_admissions.py`).**
   Naive regex masking of `"..."` strings misses Lean terms elaborated inside
   interpolated literals (`s!"...{sorry}..."`) and desynchronizes on escaped
   character quotes (`'\"'`) or raw strings (`r#"..."#`). Source admission
   scanners must tokenize before matching:
   - **Pre-mask scan of `!"..."` interpolation spans (`interpolation_end`).**
     When encountering `"` preceded by `!`, find the outer closing quote by
     tracking `{...}` brace depth and nested `"..."` string state (skipping
     `\` escapes; failing closed on unterminated literals). Before masking
     the span, scan the entire interior `source[i + 1:end]` with
     `(?i)sorry|admit|\bstop\b|\baxiom\b` and fail closed on any hit.
   - **Raw strings & char-literal quote safety (`code_only`).**
     Parse nested `/- ... -/` block comments and `--` line comments; mask
     character literals including escaped quotes (`'\"'`) while skipping
     identifier primes (`foo'`); match raw-string delimiters `r#"..."#`
     (variable `#` count, failing closed on unterminated raw strings) and
     plain `r"..."` strings without backslash-escape drift.
   - **Expanded `ADMISSION` regex with targeted false-positive guards.**
     Match `\b[A-Za-z_]*[sS]orry[A-Za-z_]*\b`,
     `\b(?:admit|admitGoal|axiom|native_decide|ofReduceBool)\b`,
     declaration-head `constant` with optional
     `private|protected|noncomputable|unsafe` modifiers and `(?!\s*:)` (so
     `constant : ...` labels are spared), and `(?<!\.)\bstop\b(?!\s*:=)` (so
     `.stop` projections and `stop := ...` field updates are spared). Exempt
     only dotted `.hasSorry` and `(?:Lean\.Elab\.)?Term\.withoutErrToSorry`.

5. **Scoped `LEAN_ABORT_ON_PANIC=1` & CI direct-binary smoke-budget wrapper
   (`hex-dev-full/scripts/ci/check_bench_verify_budget.sh`).**
   Lean normally returns a fallback value on `panic!`, allowing a verification
   executable to exit `0` despite hitting a panic path. Meanwhile, invoking
   `lake exe <bench>` inside CI can burn the smoke budget on Lake replay checks
   rather than verification itself.
   - **Per-executable subshell `LEAN_ABORT_ON_PANIC=1`.**
     Wrap each executable run in a subshell `(...)` and export
     `LEAN_ABORT_ON_PANIC=1` only for panic-audited binaries (e.g.,
     `case "$bench" in hexnumberfield_bench|hexrealalgebraic_bench) export LEAN_ABORT_ON_PANIC=1 ;; esac`),
     so a panic fallback aborts the gate immediately without leaking the env
     knob into unrelated libraries' verification environments.
   - **Direct `.lake/build/bin/<exe>` in CI; `lake exe` locally.**
     When `GITHUB_ACTIONS=true` and `.lake/build/bin/$bench` is executable,
     invoke `"$bench_exe" list` and `"$bench_exe" "$verify_command"` directly
     (supporting `verify-ci` overrides such as `hexcharpoly_bench`/`hexpolydet_bench`
     and extra fixture commands such as `hexsturm_bench check-head-fixtures`).
     Keep `lake exe` for local runs so stale binaries are rebuilt.
   - **Library filtering & wallclock budget rollout.**
     Accept `Library=bench_exe_name` pairs (filtering via `HEX_LIBRARY_FILTER`),
     emit `::warning::` (GHA) or `WARNING:` (stderr) above
     `BENCH_VERIFY_WARN_SECONDS` (default `30` s, soft warn-only), print a
     sorted slowest-first wallclock breakdown with `TOTAL`, and fail above
     `BENCH_VERIFY_HARD_CAP_SECONDS` (default `600` s; `0` disables). Use
     `BENCH_VERIFY_WARN_ONLY=1` during initial telemetry rollout to warn instead
     of failing on the hard cap; never lower scientific settings to dodge the
     cap (verdict-laundering).

6. **Post-Build C-IR `@[csimp]` Audit
   (`hex-dev-full/scripts/ci/check_rank_compiler.py`).**
   Source import checks miss silent changes in `@[csimp]` compiler-replacement
   visibility: an umbrella module can import the fast `Impl` module while the
   reference implementation silently survives in compiled entry points.
   - **Scan emitted `.lake/build/ir/*.c` after `lake build`.**
     Do not rely solely on `import` graphs or value `#guard` checks. After
     building the target executable (e.g., `lake build hexrank_bench`), read the
     generated C IR files directly (e.g., `.lake/build/ir/HexRank/Produce.c`,
     `.lake/build/ir/HexRank/Polynomial.c`).
   - **Assert `ref_calls == 0` and `impl_calls >= min_impl_calls` in
     `LEAN_EXPORT` caller bodies.**
     For module-wide producer checks, match
     `=\s*\w+_rowReduceWith(Impl)?(?:___\w+)?\(` and require at least
     `min_impl_calls` (`>= 3` in `Produce.c`) with zero non-`Impl` hits. For
     targeted caller checks, anchor on
     `^LEAN_EXPORT <ret> \w+_<caller>\([^;\n]+\)\{`, slice up to the next
     `\nLEAN_EXPORT `, match `=\s*\w+_<callee>(Impl)?\(`, and assert
     `ref_calls == 0` and `impl_calls >= min_impl_calls` (exact `['Impl']` for
     `checkRankPoly` -> `lowerCheckImpl` and `rowCheck` -> `dotImpl`).
   - **Fail fast when a `LEAN_EXPORT` definition disappears.**
     Treat a missing caller definition regex match as a hard failure rather than
     a silent pass so symbol renames cannot quietly disable the audit.

## Diff-Scoped Cost-Model Derivation Lint (hex-dev-full/scripts/check_phase4.py)

Require an adjacent `--` or `/- ... -/` complexity derivation comment on every
added or changed `setup_benchmark` since `merge-base` (pass `--all` to audit the
full tree). When parsing `git diff --unified=0`, skip all `-` lines
unconditionally after `+++ b/` so deleted Lean line comments (`--- ...`) are
never mistaken for file headers and never shift new-file line numbers.

## Transitive Call-Graph Warmup Lint (hex-dev-full/scripts/check_persistent_flint_warmup.py)

Persistent external comparator drivers amortize process startup on the first
call, so wrapper adapters can accidentally charge startup to timed batches if a
lint only checks direct call sites. Follow Lean `def`/`abbrev` references
transitively from driver calls (`Hex.BenchOracle.Flint.runOp`,
`requestNtlLineWithRetry`, `carrierLine`, `rankRequest`) up to every
`setup_fixed_benchmark` registration and enforce `warmupFirstIter := true`.

## Quick-Lookup Indexing Tables (`mathcomp-skills` Three-Entry-Point Pattern)

### Table 1: Goal-Shape-First (`templates` Entry Point)

| Goal / Term Shape | Primary Tactic / Pattern | Canonical Recipe / Notes |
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

### Table 2: Intent-First (`phrasebook` Entry Point)

| User / Engineer Intent | Recommended Tool / Idiom | Actionable Recipe |
| :--- | :--- | :--- |
| Lock down transitive axioms across corpus | `lean_axiom_closure` + `#print axioms` | Fail CI on `sorryAx`, custom `axiom`, or unapproved `Lean.ofReduceBool` |
| Verify proofs survive fresh kernel check | `scripts/lean/replay_verify.sh` (`R1`--`R3`) | Cold `lake build` + `axiom_audit.py` + `Lean.Kernel.Environment.replay` |
| Gate joint LaTeX paper + Lean supplement | `scripts/lean/paper_supplement_audit.py --strict` | Verify 0 `@[deprecated]` shims, 0 misnomers, `.bib` parity, and `INV-001` Unicode |
| Verify `@[expose]` across Lean 4 `module` boundaries | `ModuleBoundaryTests.lean` | Run `decide +kernel` / `rfl` in a separate importing module (`HexBasic.ModuleBoundaryTests`) |
| Audit certificate-tactic output & error budgets | `HexBerlekamp.CertificateSyntax` + `HexBareiss.Kernel` + `HexRCF` | Smart-constructor `Eq.refl true` reification, synchronous `mkAuxTheorem`, `.exhausted`/`.malformed`/`.rejected` split, producer-exclusion body scan |
| Gate `import all` access to sealed module internals | `check_sealed_import_all` (`scripts/check_dag.py`) | Match `(public/private/meta) import all` across every `.lean` file against exact-path `SEALED_IMPORT_ALL_ALLOWLIST` (`frozenset()` for closed modules) |
| Prevent admission bypass in interpolated strings or lexer drift | `code_only` + `ADMISSION` (`check_named_admissions.py`) | Track `{...}`/nested strings in `!"..."` before masking (`(?i)sorry\|admit\|\bstop\b\|\baxiom\b`); mask `r#"..."#` & `'\"'`; scan `admitGoal`, `constant`, `stop` |
| Fail on runtime `panic!` fallback & bound CI smoke wallclock | `check_bench_verify_budget.sh` | Export `LEAN_ABORT_ON_PANIC=1` in per-exe subshell (`hexnumberfield_bench`, `hexrealalgebraic_bench`); run `.lake/build/bin/<exe>` in GHA (`30s` warn, `600s` cap, `BENCH_VERIFY_WARN_ONLY=1` rollout) |
| Audit that `@[csimp]` replacements survive into compiled C IR | `check_rank_compiler.py` (`hex-dev-full/scripts/ci/check_rank_compiler.py`) | After `lake build`, slice `.lake/build/ir/*.c` `LEAN_EXPORT` caller bodies to next `\nLEAN_EXPORT `; assert `ref_calls == 0`, `impl_calls >= min_impl_calls`, and fail if caller missing |
| Enforce complexity derivations on changed benchmarks | `hex-dev-full/scripts/check_phase4.py` | Diff against `merge-base` (`--all` for full scan); skip all `-` lines after `+++ b/` so deleted `--- ...` comments never shift line counts |
| Prevent wrapper adapters from skewing persistent comparator timings | `hex-dev-full/scripts/check_persistent_flint_warmup.py` | Walk transitive `def`/`abbrev` edges to `setup_fixed_benchmark` and require `warmupFirstIter := true` |

### Table 3: Error / Bottleneck-First (`errors` Entry Point)

| Symptom / Error / Bottleneck | Root Cause | Remediating Fix |
| :--- | :--- | :--- |
| `depends on axiom sorryAx` | Unfinished subgoal or upstream `sorry` import | Locate culprit via `lean_axiom_closure` and route to `@lean-proof` |
| `depends on axiom Lean.ofReduceBool` | `native_decide` or `bv_decide` used in strict kernel lane | Replace with `kernel_decide` (`rfl \| decide +kernel \| omega`) |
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

---

<!-- Merged from lean-enforcement-handbook.md -->

# SK-36: Lean 4 Enforcement Engine

Enforce quality, conventions, and completeness programmatically. Every check that can be automated MUST be automated -- human review time is spent on judgement, not mechanics.

---

## Part 1 -- Script Inventory

| Script | Language | Purpose | Blocks Review? |
|---|---|---|---|
| `council_precheck.sh` | Bash | Build + sorry + conventions + git | **Yes** |
| `review_coverage.py` | Python | Theorem → review record mapping | No |
| `axiom_audit.py` | Python | Axiom contamination scan | **Yes** (if sorryAx found) |
| `metric_sync.py` | Python | Paper metrics ↔ code metrics | No |
| `zettelkasten_lint.py` | Python | ZK structural health | No |
| `retro_recon.py` | Python | RETRO Phase R automated discovery | No |
| `bridge_validator.py` | Python | Cross-module import validation | No |
| `proof_quality.py` | Python | Vacuous truth, long proof, unused hyp | No (P1 = warning) |
| `ecosystem_health.py` | Python | Skill registry, structure, integrity | No |
| `enforce_all.sh` | Bash | Run all above in correct order | Pipeline gate |
| **`workflow_gate.py`** | **Python** | **Workflow gate enforcer -- validates mandatory gates before any workflow step** | **Yes (blocking gates)** |

---

## Part 2 -- Execution Model

### 2.1 When to Run

| Event | Scripts to Run | Who Triggers |
|---|---|---|
| Before council review | `council_precheck.sh` | Gateway or reviewer |
| After completing theorem | `review_coverage.py` | Implementer |
| After build succeeds | `axiom_audit.py --generate-script` | CI |
| Before paper submission | `metric_sync.py` | Documenter |
| Weekly maintenance | `zettelkasten_lint.py` | Synthesizer |
| Starting RETRO audit | `retro_recon.py` | Audit coordinator |
| After module refactoring | `bridge_validator.py` | Ω (Integration) |
| Before milestone review | `enforce_all.sh --strict` | Gateway |
| Skill ecosystem changes | `ecosystem_health.py` | Gateway |

### 2.2 Dependency Order

```
lake build
  ├── council_precheck.sh (includes build check)
  │     └── axiom_audit.py (needs build artifacts)
  ├── proof_quality.py (static analysis, no build needed)
  ├── retro_recon.py (static analysis)
  ├── bridge_validator.py (static analysis)
  ├── metric_sync.py (reads code + paper)
  ├── review_coverage.py (reads code + review records)
  ├── zettelkasten_lint.py (reads ZK directory)
  └── ecosystem_health.py (reads skills + scripts)

enforce_all.sh orchestrates all in this order.
```

### 2.3 Exit Codes

All scripts follow this convention:
- `0` -- pass (or info-only findings)
- `1` -- warnings or issues found (non-blocking)
- `2` -- critical failure (blocks everything)

---

## Part 3 -- Integration with Skills

### 3.1 Gateway Integration

The gateway (SK-07) calls enforcement scripts at these points:

```
TASK ARRIVES → route_task()
  IF task_type == "review":
    RUN council_precheck.sh
    IF exit_code == 2: REJECT task, report build failure
    IF exit_code == 1: WARN, proceed with caution flag
    IF exit_code == 0: PROCEED normally

  IF task_type == "retroactive_audit":
    RUN retro_recon.py → produce recon_report.md
    PARSE report → extract wave schedule
    PROCEED with RETRO protocol (SK-35)

  IF task_type == "milestone":
    RUN enforce_all.sh --strict
    IF exit_code != 0: BLOCK milestone, remediate
```

### 3.2 Council Integration

Council pre-check is mandatory:

```
BEFORE any council session:
  1. council_precheck.sh → must exit 0
  2. axiom_audit.py → no sorryAx
  3. If FAIL: session BLOCKED until fixes applied
```

### 3.3 Retroactive Audit Integration

The RETRO protocol (SK-35) uses enforcement scripts at each phase:

| RETRO Phase | Scripts Used |
|---|---|
| R (Reconnaissance) | `retro_recon.py`, `bridge_validator.py` |
| E (Establish) | `council_precheck.sh`, `axiom_audit.py` |
| T (Triage) | `proof_quality.py` (finds issues to prioritize) |
| R (Review) | `review_coverage.py` (tracks progress) |
| O (Onboard) | `enforce_all.sh --strict` (graduation gate) |

---

## Part 4 -- Creating New Enforcement Scripts

When adding a new check:

### 4.1 Template

```python
#!/usr/bin/env python3
"""
[CheckName] Enforcement
[One-line purpose]
Referenced by [skill names and section numbers].

Usage:
    python3 scripts/[check_name].py [--lean-dir Project] [args...]
"""

import argparse
import sys
from pathlib import Path


def check(lean_dir: Path) -> list[dict]:
    """Run the check. Returns list of findings."""
    findings = []
    # ... implementation ...
    return findings


def main():
    parser = argparse.ArgumentParser(description='[check description]')
    parser.add_argument('--lean-dir', type=Path, default=Path('Project'))
    args = parser.parse_args()
    
    findings = check(args.lean_dir)
    
    errors = [f for f in findings if f['severity'] == 'error']
    print(f"{'✓' if not errors else '✗'} [CheckName]: {len(findings)} finding(s)")
    
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
```

### 4.2 Conventions

1. Always use `argparse` with `--lean-dir` defaulting to `Path('Project')`
2. Always include a `"""docstring"""` with usage
3. Always use `sys.exit(0)` for pass, `sys.exit(1)` for issues
4. Return structured findings as `list[dict]` with at least `severity` and `message`
5. Reference the skill(s) that use this script in the docstring
6. Add the script to `enforce_all.sh`
7. Add the script to the `ecosystem_health.py` expected scripts list
8. Add to the Script Inventory table above

---

## Part 5 -- Enforcement Anti-Patterns

| Anti-Pattern | Why It's Bad | Correction |
|---|---|---|
| Skipping council_precheck | Review on broken build wastes time | Make it the FIRST check |
| Running enforce_all.sh every commit | Too slow; blocks development flow | Run on milestones only; use individual scripts for targeted checks |
| Ignoring exit code 1 | Warnings accumulate and become errors | Address warnings within 2 sessions |
| Not updating enforce_all.sh | New scripts not integrated | Always add new scripts to the pipeline |
| Manual checks for things scripts can do | Inconsistent, error-prone | Automate everything automatable |
| Scripts that modify code | Enforcement = observe, not mutate | Scripts ONLY report; agents fix |
| Overlapping checks | Wasted time | Each script has a unique concern |
| No --strict mode | Can't distinguish advisory from blocking | Always support strict/non-strict |

---

## Part 6 -- Workflow Gate Enforcement

### 6.1 The Problem: Gate Bypass Risk

Gates documented in SKILL.md files are only as strong as the agent's willingness to follow them. Two critical gaps existed:

| Gap | Risk | Severity |
|---|---|---|
| **G5:** `council_precheck.sh` not programmatically enforced | Agent skips precheck, reviews on broken build | **High** |
| **G7:** Gateway dispatch rules exist only as pseudocode | No executable code enforces workflow ordering | **High** |

### 6.2 The Solution: `workflow_gate.py`

`workflow_gate.py` is the single, executable enforcement layer that:
1. **Defines all workflows** as structured data (not prose)
2. **Enforces step ordering** -- step B cannot run until step A has passed
3. **Runs required scripts** -- and blocks on failure
4. **Tracks state** -- persisted in `docs/tracking/workflow_state/*.json`
5. **Detects staleness** -- script results expire after 30 minutes

### 6.3 Invocation Protocol

**Rule:** Every workflow step invocation MUST be preceded by a `workflow_gate.py` call.

```bash
# Before council review:
python3 scripts/workflow_gate.py --workflow council_review --step pre_check
# Exit 0 → proceed. Exit 1 → BLOCKED.

# Before dispatching members:
python3 scripts/workflow_gate.py --workflow council_review --step dispatch_members
# Automatically checks that pre_check has passed.

# Check what's available:
python3 scripts/workflow_gate.py --list-workflows
python3 scripts/workflow_gate.py --status
```

### 6.4 Available Workflows

| Workflow | Steps | Primary Gate Script(s) |
|---|---|---|
| `council_review` | pre_check → dispatch → votes → sdr → close | `council_precheck.sh` |
| `retro_audit` | recon → establish → triage → review → onboard | All scripts in RETRO order |
| `milestone` | pre_milestone → council_all → metric_sync → release | `enforce_all.sh --strict` |
| `spec_lifecycle` | requirements → design → docs → approval | Council vote |
| `forward_sync` | extract → specify → research → implement → review → index | `council_precheck.sh`, `review_coverage.py` |
| `backward_sync` | detect → generate → apply → verify | `metric_sync.py` |

### 6.5 State Tracking

All gate checks are persisted:

```
docs/tracking/workflow_state/
  council_review_20260328.json
  retro_audit_20260328.json
  milestone_20260328.json
```

Each file records: workflow name, session ID, step statuses (passed/blocked), script results (passed/failed + timestamp + output tail), and failure reasons.

### 6.6 Enforcement Hierarchy

```
Level 1: Compile-time    @[linter] in Lean 4          Catches sorry, bare aesop, native_decide
Level 2: Pre-workflow     workflow_gate.py             Blocks workflow steps with failed gates
Level 3: Script-level     Individual scripts           Build, axioms, quality, coverage, etc.
Level 4: Pipeline-level   enforce_all.sh               All scripts in dependency order
Level 5: Workflow-level   workflow_gate.py + state      Step ordering, prerequisite chains, staleness
Level 6: Council-level    5-member vote                 Human-equivalent judgement
Level 7: Meta-level       Meta-council + calibration    Cross-council coherence, member reliability
```

Each level catches what the level below cannot. No single level is sufficient alone. The combination provides defense-in-depth for 99.99% reliability.

---

## See also

- [`../../templates/Template_Verification.md`](../../templates/core/Template_Verification.md) -- Template: What to enforce and how
- [`../../scripts/lean/`](../../scripts/lean/) -- Runnable enforcement scripts (project-agnostic)

---

## Operational Details (from `skills/lean-enforcement/SKILL.md`)

# lean-enforcement

> ⚠️ **MANDATORY** (hot-tier): blocking scripts (`council_precheck.sh`,
> `axiom_audit.py` on `sorryAx`, `workflow_gate.py` on mandatory gates) are
> hard gates -- a failure HALTS the calling workflow. Skipping Persist =
> incomplete.

## Routing

- **USE FOR:** running an individual enforcement script or the full `enforce_all.sh` pipeline; checking a build is clean before review; auditing axioms
  after a refactor; validating cross-module bridges; gating a workflow step.
- **DO NOT USE FOR:** deciding whether a proof is *correct* (delegate to `@lean-proof-review`); scoring repository quality (delegate to
  `@lean-quality-engine`); routing across skills (delegate to `@lean-gateway`).
- **TRIGGERS:** enforcement, CI gate, axiom audit, council_precheck, workflow_gate, ecosystem_health, sorry check.

## Behavioural rules (G-*)

- **G-1** (MUST): Every check that CAN be automated MUST be automated -- human review time is for judgement, not mechanics. [Trace: AC-01]
- **G-2** (MUST): `axiom_audit.py` detecting `sorryAx` MUST block the calling workflow with exit code ≠ 0. [Trace: AC-02]
- **G-3** (MUST): `council_precheck.sh` failure MUST block council convening; the workflow MUST NOT proceed to review. [Trace: AC-03]
- **G-4** (MUST): `workflow_gate.py` MUST verify all mandatory gates for a given step before that step starts. [Trace: AC-04]
- **G-5** (SHOULD NOT): The skill SHOULD NOT silently retry a failed blocking script; escalate per §Recovery & STOP instead. [Trace: AC-05]
- **G-6** (MUST): Every script invocation MUST emit a structured result (exit code, summary, artefact path) to the repository's enforcement log. [Trace: AC-06]
- **G-7** (SHOULD): When multiple scripts can answer the same question, the skill SHOULD prefer the most specific (e.g. `axiom_audit.py` over
  `enforce_all.sh` for an axiom-only question). [Trace: AC-07]
- **G-8** (MUST): On any guard failure the skill MUST escalate per §Recovery & STOP. [Trace: AC-08]

## Workflow

1. **Discover** [discover] -- identify the target gate (single script, group, `enforce_all.sh`, `lean_diagnostics` static abstract interpretation
   certificates [`NatSubTruncation`, `NatDivModByZero`, Zone DBM `decreasing_by` synthesis, Octagon conservation `±x_i ± x_j <= c`, Bourdoncle WTO loop
   widening, trace partitioning], `lean_counterexample_search` with Galois-guided hypothesis domain pruning [`analyzeHeaderHypothesisDomains` /
   `pruneHeaderNatDomain`], `lean-rules` via `node tools/lean-lsp-mcp/bin/lean-rules.js`, `pi-lens` [`pilens_ast_grep_search`, `pilens_diagnostics`] as
   sub-second structural pre-checks before `lake build`, or `pi-harness-bridge` policy/unicode gates); read the repository's `lakefile.lean` + recent
   commit log.
2. **Run** [execute] -- execute the script(s) in the order documented in [`REFERENCE.md`](lean-verification-gate-handbook.md) Part 2; capture stdout, stderr, exit code,
   artefact paths.
3. **Validate** [validate] -- interpret exit codes against the blocking-vs-advisory table; for blocking failures, HALT and route to recovery.
4. **Aggregate** [validate] -- compose a per-script status line + overall pass/fail; surface advisories without blocking.
5. **Persist** [persist] *(MANDATORY)* -- append the structured result to the enforcement log, update the CI annotation, tick the relevant gate. Skipping
   Persist = incomplete.

## Recovery & STOP

- `axiom_audit.py` finds `sorryAx` → immediate STOP; escalate to proof author; do NOT mark the workflow green.
- `council_precheck.sh` fails → STOP; fix build / sorry / convention / git state before retrying.
- `workflow_gate.py` blocks a mandatory gate → STOP; complete the prerequisite gate, then retry.
- Any blocking script crashes ×3 → STOP; file a bug against this skill.
- Confidence < 90 % about which script to invoke → STOP, ask.

## Handoffs

- **Predecessors / successors:** see FM `handoffs`.
- **Source spec:** `specs/lean/enforcement/requirements.md` -- every G-rule traces to an AC there.
- **Reference:** see [`REFERENCE.md`](lean-verification-gate-handbook.md) for the full script inventory, integration matrix, anti-patterns, and the workflow-gate enforcement
  model (original v1 content, preserved verbatim).

## Common failure modes

> AI agents commonly: silently retry a blocking failure; downgrade a hard gate
> to a soft one to "unblock progress"; run `enforce_all.sh` when a single
> script would have answered the question; skip the structured-result emit
> step; trust a green gate whose generated probe/scan manifest is stale --
> after registering new modules or targets, REGENERATE generated probe
> scripts and rerun before quoting the result, and treat per-item coverage
> gaps inside the gate's own report as findings rather than noise (a summary
> can be clean while whole namespaces went unscanned). When a report shows
> unexplained gaps, close the loop with a targeted spot-check (e.g. a
> single-declaration `#print axioms` probe) before declaring the gate clean.
> Full registry: GUARDRAILS.md §Agent failure taxonomy.


---

<!-- Merged from lean-axiom-closure-handbook.md -->

# Axiom-Closure Audit (the FinalCheck discipline)

## Why

`#print axioms foo` checks ONE declaration. A project that claims
"only the standard axioms" needs the claim over EVERY declaration,
re-checked automatically on every build, with a failure that blocks
the build. Spot checks rot; a compile-time lockdown does not.

## The instrument

`AxiomClosure.lean.tmpl` (this directory) is a small, dependency-free
Lean module defining `Audit.axiomClosureAudit (root : Name)
(allow : Array Name) : CommandElabM Unit`: it walks every constant in
the environment whose root namespace is `root`, computes each
declaration's transitive axiom closure (`Lean.collectAxioms`, the same
machinery as `#print axioms`), and throws an error naming the
declaration for every axiom outside `allow`. Internal
implementation-detail names are excluded. Full-corpus cost measured on
a Mathlib-dependent corpus of ~9k named declarations: **seconds**.

## Workflow (the FinalCheck setup discipline)

1. Vendor `AxiomClosure.lean.tmpl` into the project (e.g. `<root>/Audit/AxiomClosure.lean`),
   adjusting only the module path of the example.
2. Create the consumer file (`FinalCheckAll.lean.tmpl`): import the
   audit module + the project root, then
   `#guard_msgs (drop info) in #eval Audit.axiomClosureAudit <root> #[...allowlist]`.
3. Keep the consumer file INSIDE the library's source globs so the
   project's normal build runs it. `#guard_msgs (drop info)` drops the
   summary info line; any violation error - and only a violation
   error - fails the build.
4. The allowlist is the project's DECLARED trust base. Default:
   `#[`propext, `Quot.sound, `Classical.choice]`. Tighten it to exactly
   the axioms the project is willing to assume; every extra entry must
   have a recorded reason.

## What violations mean

- `sorryAx` - a `sorry` (or `admit`) in the closure: the proof is not
  complete. This is how incomplete proofs hide behind wrappers,
  aliases, and re-exports that per-theorem checks miss.
- `Lean.ofReduceBool` - a `native_decide` somewhere in the closure:
  compiled evaluation is trusted, not kernel-checked. Replace with
  `decide`/`native_decide`-free proofs or record an explicit,
  reviewed exception (a widened allowlist entry with a reason).
- A custom axiom name - an `axiom` declaration is in the closure:
  either remove it and prove the statement, or document it in the
  allowlist with justification.

## Behavioural rules (G-*)

- **G-1** (MUST): the audit module runs inside the project's normal
  build (source globs), not as an optional side script.
- **G-2** (MUST): the allowlist is explicit and versioned; an empty or
  implicit allowlist makes the audit meaningless.
- **G-3** (MUST): a new allowlist entry requires a recorded reason and
  a named owner decision - tightening is free, widening is a decision.
- **G-4** (SHOULD): pair with `@lean-replay-verification` R2: the
  closure audit is the per-build instrument; the replay ladder is the
  cadence.
- **G-5** (MUST -- Check 7 Barrel Completeness): verify 100% barrel
  completeness before trusting `Audit.axiomClosureAudit` -- every `.lean`
  file in the package directory MUST be transitively imported by the
  root barrel module imported by `FinalCheckAll.lean`, otherwise
  unimported orphan modules silently bypass `Lean.collectAxioms`.
- **G-6** (SHOULD -- Check 7 Constructive Gate): for first-order
  decidable `Nat`/`Int`/`Bool`/`BitVec` modules, audit with a tightened
  constructive allowlist `#[`propext, `Quot.sound]` (excluding
  `Classical.choice`) and eliminate accidental `Classical.choice`
  leakage via `Bool.and_eq_true`, `decide_eq_true_eq`, `omega`, or
  `bv_decide` (`constructive-decidable-reduction`).

## Pitfalls

- The audit checks declarations under ONE root namespace; imported
  dependencies (Mathlib, core) are trusted at their own guarantee.
  State the boundary.
- `#eval` runs at elaboration: the consumer file re-runs the audit on
  every rebuild of itself - that is the point, but keep the consumer
  small so rebuilds stay fast (the audit itself is seconds).
- Compile-time `decide`-heavy environments may see slower elaboration
  of the consumer file; that cost is the audit running.
- Name-literal allowlist entries (`propext`, not "propext" strings):
  the parameter is `Array Name`.

## Verification

- The consumer file builds as part of `lake build` and is silent.
- Deliberately introducing a `sorry` makes the build FAIL with
  `<name> : axiom closure contains sorryAx` - verify the failure path
  once during setup.
- The summary line (dropped by the guard in CI) is printable by
  running the same `#eval` without the guard; quote checked/violation
  counts as the audit evidence.

## Recovery

- If `Audit.axiomClosureAudit` reports `sorryAx`, trace the offending declaration via `#print axioms` and hand off to `@lean-proof` to close the open subgoal.
- If `Lean.ofReduceBool` appears, replace `native_decide` with kernel-checked `decide` / `omega` or obtain explicit owner sign-off before widening the
  allowlist.

## Handoffs

- **Predecessors:** `@lean-replay-verification` (R2 cadence), `@lean-deep-audit` (P1 trust-base lockdown).
- **Successors:** `@lean-proof-review` (single-module audit), `@lean-enforcement` (CI gate execution).


---

<!-- Merged from lean-replay-verification-handbook.md -->

# Replay Verification After Sorry Removal

## Why

An incremental `lake build` re-elaborates only changed modules. That is
enough to kernel-check the edited proof, but it is NOT evidence that the
tree's acceptance is real: stale `.olean` artifacts, a partially applied
edit, or a single kernel release's bug can all make a tree "finish
successfully" without the completed proof being re-checked from a cold
state. Trust in a finished proof should rest on a replay ladder, not on
one incremental green build.

## The replay ladder (R1 -> R4, increasing independence)

- **R1 - fresh kernel replay (same kernel, cold state).** A full build
  from a clean build directory (`lake clean` + `lake build`, or a fresh
  worktree's first build). Kills every stale-artifact and partial-state
  false-accept class. REQUIRED on the commit that removes a `sorry`.
- **R2 - axiom-closure audit.** `#print axioms` over the touched
  declarations (or a project-wide axiom audit against an explicit
  expected-axioms allowlist). `sorryAx` and any non-standard axiom in
  the closure = FAIL. This bounds the trust base to the named axioms
  and catches sorries hiding behind wrappers or aliases.
  EXECUTOR: the `lean-axiom-closure` skill supplies a compile-time
  metaprogram that checks every declaration's closure inside the
  project's normal build (the FinalCheck discipline) - prefer it over
  per-theorem spot checks wherever the project can vendor one module.
- **R3 - cross-version replay.** Rebuild the same proofs at the next
  toolchain pin when one is available. A different kernel RELEASE is
  the practical second opinion; institutionalize via the project's
  upgrade/migration campaign rather than ad-hoc. A deferral (no newer
  pin yet) MUST be recorded, not skipped silently.
- **R4 - independent-kernel recheck (load-bearing results).** Export
  the proofs and check them with an independent implementation.
  Known checkers: trepplein (Scala; genuinely independent lineage;
  checks Lean's exported proof terms) and lean4lean (complete Lean 4
  typechecker written in Lean; fast enough for Mathlib-scale corpora,
  but derived from the C++ kernel, so it shares some implementation
  bug classes - weaker independence, still useful). Record WHICH
  checker and version, and the caveat.

## Behavioural rules (G-*)

- **G-1** (MUST): the commit that removes a `sorry` MUST record R1
  replay evidence: toolchain (exact pin/SHA), job/module count,
  exit status. "It builds" from an incremental build is not replay
  evidence. [R1]
- **G-2** (MUST): the R2 axiom-closure audit MUST pass against an
  explicit allowlist of expected axioms; empty or missing allowlist
  makes the audit meaningless. [R2]
- **G-3** (MUST NOT): an incremental build MUST NOT be presented as
  replay evidence in a review, ledger, or commit message. [R1]
- **G-4** (MUST): when a newer toolchain pin exists, R3 MUST either
  run or carry a recorded deferral with the reason. [R3]
- **G-5** (SHOULD): load-bearing result batches SHOULD get R4 with a
  named independent checker; record checker name, version, and the
  lineage caveat when the checker shares kernel lineage. [R4]
- **G-6** (MUST NOT): a cold replay MUST NOT destroy shared in-flight
  state on a multi-writer tree without coordination - clean in an
  agreed window or an isolated worktree, never under active lanes.

## Workflow

1. Identify the proof-completion event (sorry removed / new theorem
   accepted as load-bearing).
2. Run R1 (cold full build); capture pin, job count, rc into the
   commit message or ledger.
3. Run R2 against the expected-axioms allowlist; quote the verdict.
4. Check R3 status: is a newer pin available? Run it via the
   project's migration flow or record the deferral.
5. For load-bearing batches, run R4 with trepplein or lean4lean and
   record checker + version + lineage caveat.
6. Link the replay evidence from the review record (commit, ledger,
   or review file) so a later reader can re-derive it.

## Pitfalls

- Incremental green build presented as replay (G-3) - the most common
  laundering of weak evidence.
- After `lake clean`, dependency caches (e.g. Mathlib's) must be
  re-fetched; budget for it, do not silently skip it.
- `#print axioms` on a wrapper can look clean while the INNER lemma
  is sorry-ed - audit the full closure, not one name.
- lean4lean shares code lineage with the C++ kernel; trepplein covers
  exported proof terms but check its format-version coverage against
  the toolchain's export format.
- A replay re-runs everything: on multi-writer trees coordinate the
  clean (G-6) or other lanes' tooling will fight the missing artifacts.

## Verification

- R1 evidence present (pin, job count, rc) for the sorry-removal commit.
- R2 verdict quoted against the named allowlist: no `sorryAx`, no
  non-standard axioms.
- R3 run or deferred-with-reason, recorded.
- R4 (when applicable): checker name + version + caveat recorded.

## Recovery

- If R1 (`lake clean` + `lake build`) fails on a tree that passed incrementally, treat the proof as unverified and hand back to `@lean-proof` or
  `@lean-build` to fix the hidden stale-artifact dependency.
- If R2 surfaces `sorryAx` or an unexpected axiom in the closure, block acceptance and route to `@lean-axiom-closure` / `@lean-proof`.

## Handoffs

- **Predecessors:** `@lean-proof` (sorry removed), `@lean-proof-review` (single-proof review).
- **Successors:** `@lean-axiom-closure` (R2 compile-time lockdown), `@lean-quality-engine` (milestone QA gate).

