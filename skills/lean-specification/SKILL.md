---
name: "lean-specification"
description: |
  USE FOR: Design theorem specifications for Lean 4 proofs.
  DO NOT USE FOR: actual proof writing (@lean-proof).
  TRIGGERS: specification, theorem spec, three-part spec, lemma plan.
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
  - agent:gateway
  - skill:lean-research
  successors:
  - skill:lean-proof
  - skill:lean-proof-review
  - skill:lean-retro-methodology
metadata:
  version: 0.5.6
  source_spec: skills/lean-specification/SKILL.md (this file)
  last_reviewed: '2026-12-26'
---

# Lean 4 Theorem Specification
Structured process for specifying theorems before implementation. Every theorem passes through Specify →
Design → Implement →
Review →
Merge, with each
stage tracked by document templates.
---
## Routing
- **USE FOR:** Design theorem specifications for Lean 4 proofs. Use when planning new theorems, lemmas,
  definitions, or tactics.
  Covers the
  three-part
  specification (requirements, design, documentation), lifecycle management, dependency analysis, and
  integration with the review
  council.
- **DO NOT USE FOR:** actual proof writing (use @lean-proof); requirement extraction (use
  @lean-doc-sync); review (use
  @lean-proof-review).
- **TRIGGERS:** specification, theorem spec, three-part spec, lemma plan, tactic plan.
## Workflow
1. Identify the artifact: new theorem, new lemma, new definition, or new tactic.
2. Apply the three-part specification template from the body (signature, intent, traceability); verify Mathlib
  primitives exist at
  the pin.
3. Run mandatory specification fidelity checks before approving:
   - **Check 5 (Necessity & Sufficiency `↔` Pairing):** Every executable `Bool` checker `f ... : Bool` or
  decidable predicate MUST
  specify
     both soundness and completeness (`f x = true ↔ Spec x`), never a one-way `f x = true -> ...` implication
     alone
     (`ONE_WAY_BOOL_CHECKER`).
4. For transition correspondence, list required observable traces independently of both models.
   Check each trace from a related initial pair and verify its required final state.
## Recovery & STOP
- STOP if the artifact is informal -- extract requirements via `@lean-doc-sync` first.
- STOP if the spec depends on Mathlib primitives missing at the pin -- escalate to `@lean-research`.
- STOP if reviewer would reject on grounds the body covers (vacuous truth, missing hypothesis) -- fix before
  publishing.
## Hex Governance, Fallback Discipline & Principle 7
- **Reports do not override SPEC:** `reports/` are research outputs, not policy. When a report finds code
  contradicting SPEC, align/roll back the code; edit SPEC only for internal contradiction or mathematical
  impossibility.
- **Headline Correctness Theorem Gate (`done_through >= 4`):** Each library bumping `done_through` past Phase 4
  must carry one end-to-end headline correctness theorem in its theory companion (named in the per-library SPEC).
  Intermediate lemmas must be load-bearing for that theorem or explicitly justified as public API, checker, or
  regression guard; dead-weight collections block the bump.
- Classify every `Option` fallback as `unreachable-by-pipeline-invariant` (citing `helperOpt?_isSome_of_<precondition>`)
  or `audited-emergency-value` (with audited call sites). Ban unclassified silent `none => fallback` total wrappers.
- **Principle 7 (Scaffolding applies only to proofs):** never commit wrong-complexity placeholder `def`s; roll back
  the phase instead of weakening benchmarks. See handbook for full discipline and checklist.
- **Single-Adapter Isolation (volatile toolchain APIs):** confine unstable internal imports (e.g.,
  `Lean.Meta.Sym.Arith`) to one adapter library (`HexReflect` -> `Hex.Reflect`). Keep public ops
  capability-polymorphic with no fixed transformer order so callers run in standalone `SymM` (`SymM.run` once) or
  host `GoalM` (no nested `SymM.run`). Never duplicate `Sym.Arith.State`, call private helpers, or add a second
  parser; audit pinned declarations and isolate upstream churn to that one adapter.
- **Explicit Lawful Plan-Value Dispatch & Benchmark-Gated Adoption (`hex-dev-full/HexPolyFast/SPEC/hex-poly-fast.md`):**
  keep the semantic reference intentionally quadratic over minimal typeclasses (`DensePoly.mul` over `[Add R] [Mul R]`).
  For representation aliases (`ZPoly`, `FpPoly`), pass explicit `MulPlan R` structure values (`mul`, `square`, `slice`
  plus erased `mul_eq`/`square_eq`/`coeff_slice` laws) instead of competing typeclasses or a separate `Zero R`
  parameter. *"A fast kernel that no existing consumer selects is not a completed optimization"*: audit downstream
  hot paths and switch each call site only when its own benchmark crosses over.
- **Pure Deterministic Las Vegas `Rand` Discipline (`hex-dev-full/HexBasic/Rand.lean`):** thread state explicitly via
  `Rand -> Except RandError (α × Rand)` (no `IO`, monad, or global RNG); randomness may affect runtime, never result.
  Draw bounded values via rejection sampling (`c < t - t % bound` with `w = bound.log2 / 64 + 1`, `t = 1 <<< (64 * w)`)
  to eliminate modulo bias. Return `.exhausted attempts rand'` carrying the advanced state so callers resume rather
  than replay failed streams; treat splitmix64 as non-cryptographic and keep probability proofs on ideal samplers.
- **Decouple Soundness from External-Comparator Compatibility (`hex-dev-full/HexGraphIso/SPEC/hex-graph-iso.md`):**
  keep Lean correctness theorems (`Isomorphic G H <-> canon G = canon H` over declarative `canonSpecKey`) independent
  of external-tool compatibility (e.g., pinned nauty 2.9.3 conformance). Share one coordinate system (seeding child
  refinement codes with the parent's cell count) so recorded codes compare directly with the checker, without baking
  comparator assumptions into any Lean theorem.
- **Structural-Envelope `--check` Validation for Cross-RNG Generators (`hex-dev-full/scripts/dev/validate_latticegen.py`):**
  when porting benchmark generators across RNGs (GMP vs POSIX LCG), entry-for-entry equality fails. Assert structural
  envelopes in CI via `--check` against committed inputs and golden metadata: triangularity, size-reduction bounds,
  diagonal bit-length profiles with explicit `<= 1`-bit float-vs-integer tolerance (`floor((2d-i)^(6/5))`),
  block/circulant structure, and modular sum invariants (`h(1) = 0 mod q`).
- **Explicit Enumeration-Order Contract & Zero-Boundary Definition (`hex-dev-full/HexDeterminantalIdeal/SPEC/hex-determinantal-ideal.md`):**
  specify combinatorial enumeration order explicitly in the SPEC (e.g., `selectedColumnTuples r n` uses colexicographic
  order grouped by last entry `01, 02, 12, 03, 13, 23`, not Python `itertools.combinations`'s lexicographic order,
  so external oracles must sort by reversed tuple), and fix boundary cases (`r = 0` -> `[#v[]]`, `0 x 0` det = `1`)
  by definition rather than ad-hoc special-case branches.
## Handoffs
- **Predecessors:** `agent:gateway`, `skill:lean-research`.
- **Successors:** `skill:lean-proof`, `skill:lean-proof-review`, `skill:lean-retro-methodology`.
---
## Detailed reference
- **Layer-1 Fast Lookup Card (read first)**: [`references/cards/lean-specification-tables.md`](../../references/cards/lean-specification-tables.md)
Full encyclopedic reference, decision trees, and lookup tables live in
[`references/handbooks/lean-specification-handbook.md`](../../references/handbooks/lean-specification-handbook.md) .
## See also
- [`../../references/handbooks/lean-specification-handbook.md`](../../references/handbooks/lean-specification-handbook.md) --
  Complete
  `lean-specification` Handbook
- [`../lean-gateway/SKILL.md`](../lean-gateway/SKILL.md) -- Top-level skill router
