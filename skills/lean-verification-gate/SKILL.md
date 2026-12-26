---
name: "lean-verification-gate"
description: |
  USE FOR: deterministic Lean 4 CI gates: axiom-closure lockdown, cold kernel replay, and pre-review checks.
  DO NOT USE FOR: semantic proof review (@lean-proof-review) or council voting (@lean-review-council).
  TRIGGERS: verification gate, enforcement, axiom closure, print axioms, replay verification, CI gate.
tier: hot
runtime_targets:
- copilot-cli
- claude-code
- antigravity
- pi
- cursor
- gemini-cli
dispatch_targets: []
handoffs:
  predecessors:
  - skill:lean-proof
  - skill:lean-kernel-optimization
  - skill:lean-proof-repair
  successors:
  - skill:lean-proof-review
  - skill:lean-review-council
  - skill:lean-doc-sync
metadata:
  version: 0.6.5
  source_spec: Unified from lean-enforcement, lean-axiom-closure, lean-replay-verification, and Hex gates
  last_reviewed: '2026-12-26'
---

# Lean 4 Deterministic Verification Gate

Run deterministic trust gates over a Lean 4 build before semantic human/council review.

## Routing
- **USE FOR:** `#print axioms` lockdown (`[propext, Classical.choice, Quot.sound]`), cold kernel replay
  (`lake build` / `lean4checker`), zero-`sorry` / `autoImplicit false` linting, and pre-council CI checks.
- **DO NOT USE FOR:** single-file faithfulness review (`@lean-proof-review`) or whole-corpus scoring (`@lean-corpus-audit`).

## Workflow
1. **Static & Hygiene Gate** -- Run `lean_diagnostics`, `lean-rules`, and `paper_supplement_audit.py` for
   `0 sorry`, `0 admit`, `0 @[deprecated]` shims, `autoImplicit false`, scoped `INV-001` Unicode, and
   `0` forbidden `native_decide` (`Lean.ofReduceBool`).
2. **Manifest & Axiom Closure** -- Regenerate `#print axioms` probes (`axiom_audit.py --generate-script`),
   run `lean_axiom_closure`, and verify `[propext, Classical.choice, Quot.sound]`.
3. **Cold Kernel Replay** -- Run `scripts/lean/replay_verify.sh` / `cold_kernel_replay.lean` across 100%
   of `.olean` constants with `0` warnings.
4. **Gate Certificate** -- Quote exact scanned module/constant counts and only tools physically executed
   before handing off to `@lean-review-council` or `@lean-doc-sync`.

## Imported claims

Pin the submission and independently supplied claim and toolchain. Compare the submitted declaration against
the reference type, then check replay and transitive axiom closure separately. Record exact target and any
skipped/unavailable checks; see
[imported claim checks](../../references/handbooks/lean-verification-gate-handbook.md#imported-claim-checks).

## Module-boundary & certificate-tactic gates

- **Cross-module reducibility (`ModuleBoundaryTests.lean`)** -- Test `decide +kernel` / `rfl` from a separate
  importing module to catch missing `@[expose]` under Lean 4's `module` system (`HexBasic.ModuleBoundaryTests`).
- **Certificate reification & producer-exclusion audit** -- Reify via smart constructors with `Eq.refl true`
  proof slots, disable `debug.skipKernelTC` and `Elab.async`, synchronously check a fresh `mkAuxTheorem`
  (`.thmInfo`), separate `Except Error` outcomes (`.exhausted` / `.malformed` / `.rejected`), and scan proof
  bodies/auxiliaries so no search/producer declarations leak into quoted proofs (`HexBerlekamp.CertificateSyntax`,
  `HexBareiss.Kernel`, `HexRCF`).
- **Sealed `import all` exact-path allowlist (`check_dag.py`)** -- Treat `import all` as a trusted-internals
  escape hatch exposing private constructors and hidden bodies. Scan all non-`.lake` `.lean` files (including
  `conformance/` and `bench/`) against `SEALED_IMPORT_ALL_ALLOWLIST` with exact reviewed paths only (no
  suffix/directory wildcards).
- **Interpolated-string admission bypass & lexer-aware scan (`check_named_admissions.py`)** -- Mask comments,
  raw strings (`r#"..."#`), and char literals (`'\"'`) before scanning, and inspect `!"..."` interpolated
  spans (`s!"...{sorry}..."`) with brace/nested-string tracking before masking. Catch `admitGoal`,
  declaration-head `constant` (excluding `constant :`), and non-field `stop` (excluding `.stop`, `stop :=`).
- **Scoped `LEAN_ABORT_ON_PANIC=1` & CI smoke-budget wrapper (`check_bench_verify_budget.sh`)** -- Export
  `LEAN_ABORT_ON_PANIC=1` inside a per-executable subshell for panic-audited binaries (e.g.,
  `hexnumberfield_bench`, `hexrealalgebraic_bench`) so returned panic fallbacks fail the gate without leaking
  across libraries. Under `GITHUB_ACTIONS=true`, run built `.lake/build/bin/<exe>` directly (avoiding `lake exe`
  replay overhead); keep `lake exe` locally for freshness. Enforce `30s` soft warn (`BENCH_VERIFY_WARN_SECONDS`),
  `600s` hard cap (`BENCH_VERIFY_HARD_CAP_SECONDS`), and `BENCH_VERIFY_WARN_ONLY=1` for initial telemetry rollout.
- **Post-Build C-IR `@[csimp]` Audit (`check_rank_compiler.py`)** -- After `lake build`, scan generated
  `.lake/build/ir/*.c` inside `LEAN_EXPORT` caller bodies (sliced to the next `\nLEAN_EXPORT `) and assert
  `ref_calls == 0` and `impl_calls >= min_impl_calls` (e.g., `rowReduceWithImpl`, `lowerCheckImpl`, `dotImpl`)
  so silent visibility drops cannot leave slow reference paths compiled in.
- **Diff-Scoped Cost-Model Derivation Lint (`check_phase4.py`)** -- Require an adjacent `--` or `/- ... -/`
  complexity derivation comment on every added/changed `setup_benchmark` since `merge-base` (`--all` for full
  tree); in `git diff --unified=0`, skip all `-` lines unconditionally after `+++ b/` so deleted `--`
  comments (`--- ...`) never shift line numbers.
- **Transitive Call-Graph Warmup Lint (`check_persistent_flint_warmup.py`)** -- Follow Lean `def`/`abbrev`
  references transitively from persistent comparator driver calls (`Hex.BenchOracle.Flint.runOp`,
  `requestNtlLineWithRetry`, `carrierLine`, `rankRequest`) up to `setup_fixed_benchmark` registrations and
  enforce `warmupFirstIter := true`, preventing wrapper adapters from charging startup to timed batches.
  See [Hex gates](../../references/handbooks/lean-verification-gate-handbook.md#cross-module-reducibility--certificate-tactic-gates).

## Recovery & STOP
- Any custom `axiom`, `sorryAx`, `@[deprecated]` shim, or unapproved `Lean.ofReduceBool` / `Lean.trustCompiler`
  is a hard blocker; return to `@lean-proof` or `@lean-kernel-optimization`.
- Quote scanned counts; never treat a stale manifest or unexecuted binary as a pass.

## Handoffs
- **Predecessors:** `lean-proof`, `lean-kernel-optimization`, `lean-proof-repair`.
- **Successors:** `lean-proof-review`, `lean-review-council`, `lean-doc-sync`.

## Detailed reference
- **Card**: [`../../references/cards/lean-verification-gate-tables.md`](../../references/cards/lean-verification-gate-tables.md)
- **Handbook**: [`../../references/handbooks/lean-verification-gate-handbook.md`](../../references/handbooks/lean-verification-gate-handbook.md)
- **Protocol**:
  [`../../references/protocols/double-blind-paper-and-supplement-release.md`](../../references/protocols/double-blind-paper-and-supplement-release.md)
- **Template**: [`../../templates/core/Template_Verification.md`](../../templates/core/Template_Verification.md)

## See also
- [`../lean-proof-review/SKILL.md`](../lean-proof-review/SKILL.md) -- 4-layer semantic proof review
- [`../lean-corpus-audit/SKILL.md`](../lean-corpus-audit/SKILL.md) -- Whole-corpus 7-dimension audit
