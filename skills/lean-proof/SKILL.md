---
name: "lean-proof"
description: |
  USE FOR: writing Lean 4 proofs one tactic at a time, fixing tactic errors by priority, planning sorry placeholders.
  DO NOT USE FOR: reviewing existing proofs (@lean-proof-review).
  TRIGGERS: prove, tactic, sorry, unsolved goals, motive is not type correct.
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
  - skill:lean-setup
  - skill:lean-specification
  - skill:lean-research
  successors:
  - skill:lean-proof-review
  - skill:lean-mwe
  - skill:lean-retro-methodology
metadata:
  version: 0.6.3
  source_spec: specs/lean/proof/requirements.md
  last_reviewed: '2026-12-26'
r_caveats:
- F1
- F6
---

# lean-proof
> ⚠️ **MANDATORY** (hot-tier): the gates in §Behavioural rules and the Persist
## Routing
- **USE FOR:** writing Lean 4 proofs one tactic at a time with `done`-driven diagnostics; resolving errors in
  syntax → type →
  unsolved-goals
  → linter
  order; planning `sorry` placeholders so the hardest case is attacked first; cleaning a working proof into
  its minimal form;
  recovering
from `motive is
  not type correct` via generalise-then-instantiate.
- **DO NOT USE FOR:** reviewing or auditing existing proofs (use `@lean-proof-review`); project-level QA
  orchestration (use
  `@lean-corpus-audit`);
## Workflow
1. **Discover** [discover] -- read the target theorem, locate its spec via `lean_navigate` (`{"operation":
  "definition" | "hover", ...}`) or `lean_lookup_symbol` (`{"symbol":
  "..."}`), list open
  `sorry`s and
   existing
   diagnostics via `lean_diagnostics` (`{"filePath": "..."}`, which also runs the Rust/WASM `lean-analyzer`
   static abstract
   interpretation
engine for
   `NatSubTruncation`, `NatDivModByZero`, Zone DBM `decreasing_by` synthesis, Octagon conservation `±x_i ± x_j
   <= c`, Bourdoncle
   WTO loop
widening, and
   trace partitioning certificates). Confirm `lake env lean` resolves (else hand back to `@lean-setup`).
2. **Plan** [discover] -- pick the target theorem (not a helper lemma); within it, pick the hardest case. If
  the theorem statement
  is newly
   authored or
## Recovery & STOP
- Same error class fails ×3 attempts → STOP, escalate to human or hand off to `@lean-mwe` to isolate the
  failure.
- Scope drift (edit outside the target theorem, its helper lemmas, or its imports) → immediate STOP, re-anchor
  on the target.
- Confidence < 80 % on tactic strategy → STOP and hand off to `@lean-research`.
- Context degradation signals (≥2 from AGENTS.md -- repeated tactic, ignored prior diagnostic, persona drift) →
  recommend a fresh
  session and
  re-anchor the
  theorem.
## Handoffs
- **Predecessors / successors**: see FM `handoffs`. Typical inbound: `@lean-setup`
  confirms toolchain;
  `@lean-specification`
  supplies the theorem; `@lean-research` supplies tactic strategy. Typical outbound: `@lean-proof-review`
  audits; `@lean-mwe` if
  stuck;
  `@lean-retro-methodology` records the pattern.
- **Source spec**: `specs/lean/proof/requirements.md` -- every G-rule traces to an AC there.

## `@[simp, grind =]` & Characteristic Traps
- Keep `@[simp]`-only when promoting to `@[simp, grind =]` fails on: `dite`-headed LHS (e.g., `Array.getD` -> WHNF
  panic), `let`-wrapped conclusions (non-bare `Eq`), params only under a binder (`ofFn (fun ...)`) or inside a
  reducible type wrapper (`GFq p n h`), or dropped data params.
- `grind` knows `Lean.Grind.CommRing` axioms, NOT characteristic `p`: discharge concrete char-`p` facts via
  `ext_toNat; simp only [toNat_mul, toNat_add, toNat_ofNat]; decide`.
- `*_semiring`/`*_ring` lemmas using `local instance Semiring.natCast` silently miss canonical `NatCast` goal
  terms; use the general explicit-zero-hyp lemma or a defeq `have` bridge. See handbook for full taxonomy.

## Hex Extensible Tactic Dispatch
- Declare tactic keywords as non-reserved atoms (`syntax &"kw" : tactic`) so downstream identifiers remain valid.
- Guard handler traps with `@[no_fallback]` and dispatch via a reverse-registration catch-all (latest handler wins).
- Return a 4-way outcome (`notApplicable` / `declined` / `success` / `failure`), pass per-call `optConfig`, and
  emit closed proofs synchronously via `addClosedProof` (`mkAuxLemma`, async off, no reuse). See handbook for details.
- **Dual-mode tactic ergonomics (`hex-dev-full/HexCharPoly/SPEC/hex-char-poly.md`):** bare `char_poly` closes
  `charPoly A = p` in either orientation, while `char_poly A` introduces `poly` and `charPoly_eq` into the local context.

## Proof-Carrying Structure Traps (`GetElem?` & `toList_inj`)
- **`GetElem?` metavariable trap:** in structure proof fields, write `∀ (m : Mono n) (c : R), terms.get? m = some c → c ≠ 0`
  (or `∀ m, terms.get? m ≠ some 0`), NOT `∀ m c, terms[m]? = some c` (instance gets stuck on a metavariable).
- **`toList_inj` `DecidableEq` trap:** `deriving DecidableEq` fails on proof-carrying structures. Compare ordered `toList`
  entries under `[DecidableEq R]`, recover map equality with `Std.ExtTreeMap.toList_inj`, and close via proof irrelevance.
  Avoid derived `BEq` and direct `Vector.compare` (`Array.instDecidableEq`/`Array.compareLex` block module-mode replay).

## Detailed reference
- **Layer-1 Fast Lookup Card (read first)**: [`references/cards/lean-proof-tables.md`](../../references/cards/lean-proof-tables.md)
Full encyclopedic reference, decision trees, and lookup tables live in
[`references/handbooks/lean-proof-handbook.md`](../../references/handbooks/lean-proof-handbook.md) .
## See also
- [`../../references/handbooks/lean-proof-handbook.md`](../../references/handbooks/lean-proof-handbook.md) -- Complete
  `lean-proof` Handbook
- [`../lean-gateway/SKILL.md`](../lean-gateway/SKILL.md) -- Top-level skill router
- [`tests/example.yaml`](tests/example.yaml) -- Smoke test
- [`tests/matcher-transparency.yaml`](tests/matcher-transparency.yaml) -- Smoke test
