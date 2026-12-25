---
name: "lean-proof-refactor"
description: |
  USE FOR: slimming long proofs, helper-lemma extraction, and Abstraction-Concrete Duality (@[csimp] bridges).
  DO NOT USE FOR: soundness review (@lean-proof-review) or SWAR tuning (@lean-kernel-optimization).
  TRIGGERS: long-proof, decompose proof, slim proof, abstraction-concrete, helper-lemma extraction.
tier: warm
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
  - skill:lean-corpus-audit
  successors:
  - skill:lean-kernel-optimization
  - skill:lean-proof-review
  - skill:lean-proof
metadata:
  version: 0.5.0
  source_spec: campaign methodology + WAVE-13 G1 Abstraction-Concrete Duality & coupling_scanner
  last_reviewed: '2026-11'
---

# Lean Proof Refactoring & Abstraction-Concrete Duality

Turn long or duplicated proofs into short callers backed by reusable abstract lemmas; keep executable `def` kernels concrete (`WAVE-13 G1`).

## Routing
- **USE FOR:** `CUT / CONSIDERED-NEGATIVE / DEFER` triage, shared-lemma extraction, ordered-ring generalization, `rfl`/`@[csimp]` bridges.
- **DO NOT USE FOR:** first-time proving (`@lean-proof`), correctness review (`@lean-proof-review`), tautology triage (`@lean-tautology-triage`).

## Workflow
1. **Scan & Classify** -- Run `scripts/lean/proof_quality.py --lean-dir <dir>` and `python3 -m altproof.coupling_scanner`
   (`abstraction-safe`, `nat-mixed`, `real-specific`).
2. **Auto-Slim & Harvest** -- Run `lean_autoslim`
   (`{"filePath": "<file.lean>", "apply": true, "allowAltProofImport": true}`) or
   `python3 scripts/lean/altproof/cli.py autoslim <file.lean> --apply --allow-altproof-import` for strictly shorter
   0-error/0-`sorry` `ALTPROOF-ROUTE` quickfixes; harvest recurring patterns into `packages/altproof/` (`GT-68`).
3. **Adjudicate & Rename** -- Extract (`CUT`) only when reused (`>= 2` sites); log `CONSIDERED-NEGATIVE` on single-use glue.
   Delete `@[deprecated]` shims and log renames (`GT-66`).
4. **Apply `WAVE-13 G1`** -- Abstract in `Prop` (`[CommRing R] [LinearOrder R] [IsOrderedRing R]`); stay concrete in hot `def`s
   (avoiding parametric WHNF penalties; `rfl` adds `<= 1%`).
5. **Apply `PROOF-LAW-1..4` (`proof-total-v1`)** -- Minimize `lean4export` replay (`P`): strip `omega`/`lia`/non-literal `decide`;
   use `Nat.rec`/`Or.elim`/`Eq.ndrec` over equation-compiler recursion; specialize to `Fin n` + `countFin`;
   profile `sub.ndjson` vs `spec.ndjson` `ie` watermarks.
6. **Gate & Slice** -- Confirm 0 errors/warnings under `lake build`, regenerate `#print axioms` manifests,
   and run `altproof tree-shake` for supplements.

## Recovery & STOP
- Revert immediately and log `CONSIDERED-NEGATIVE` if extraction fails to compile, needs >8 context args, or adds net complexity without reuse.
- On stale-`.olean` errors, retry targeted `lake build` once before diagnosing a regression.

## Handoffs
- **Predecessors:** `lean-proof`, `lean-corpus-audit`.
- **Successors:** `lean-kernel-optimization`, `lean-proof-review`, `lean-proof`.

## Detailed reference
- Card: [`../../references/cards/lean-proof-refactor-tables.md`](../../references/cards/lean-proof-refactor-tables.md)
- Handbook: [`../../references/handbooks/lean-proof-refactor-handbook.md`](../../references/handbooks/lean-proof-refactor-handbook.md)
- Templates: [`../../templates/core/Template_Refactoring.md`](../../templates/core/Template_Refactoring.md),
  [`../../templates/core/Template_ComputableTwin_Csimp.md`](../../templates/core/Template_ComputableTwin_Csimp.md)

## See also
- [`../lean-kernel-optimization/SKILL.md`](../lean-kernel-optimization/SKILL.md)
- [`../lean-gateway/SKILL.md`](../lean-gateway/SKILL.md)
