---
title: Lean Specification Handbook
status: reference
extracted_from: skills/lean-specification/SKILL.md
extracted_on: '2026-05-27'
scope: Full body content
loader_hint: Load when @lean-specification routes here for details; not needed for
  the dispatch decision.
---

## Quick-Lookup Indexing Tables (`mathcomp-skills` Three-Entry-Point Pattern)

### Table 1: Goal-Shape-First (`templates` Entry Point)

| Goal / Term Shape | Primary Tactic / Pattern | Canonical Recipe / Notes |
| :--- | :--- | :--- |
| Informal claim `If X then Y` | 3-Part Spec (Preconditions, Postconditions, Witness) | Include explicit non-vacuity `example` / `∃` witness |
| Arithmetic invariant over differences/ratios | Truncation-safe carrier selection | Guard `b ≤ a` on `Nat` or state over `Int` / `ℚ` / `ℝ` |
| Computable algorithm + algebraic theory | Abstraction-Concrete Duality spec | State `Prop` theorems on abstract `specFn`; link `fastFn` via `@[csimp]` |
| Total wrapper over partial `helperOpt?` | Hex Fallback Discipline | Classify as `unreachable-by-pipeline-invariant` or `audited-emergency-value`; never silent `none => fallback` |
| Library bumping `done_through >= 4` | Headline Correctness Theorem Gate | Single end-to-end headline theorem in theory companion; intermediate lemmas load-bearing or justified API/checker/guard |
| Consumer calling unstable toolchain/internal API (`Lean.Meta.Sym.Arith`) | Single-Adapter Isolation (`HexReflect` -> `Hex.Reflect`) | Confine imports to one adapter; keep public ops capability-polymorphic (standalone `SymM.run` once, host `GoalM` no nested run); phase-index growing vs sealed state |
| Fast kernels over abbreviation types (`ZPoly`, `FpPoly`) sharing generic algorithms | Explicit Lawful Plan-Value Dispatch (`MulPlan R`) | Keep reference `DensePoly.mul` quadratic over `[Add R] [Mul R]`; pass explicit `MulPlan R` values with erased laws (no typeclass, no extra `Zero R`); adopt downstream only after crossover benchmark |
| Deterministic randomized / Las Vegas search in pure Lean | Pure `Rand` threading + rejection sampling (`Hex.Rand`) | Signature `Rand -> Except RandError (alpha x Rand)` (no `IO`/monad/global RNG); reject `c >= t - t % bound`; return `.exhausted attempts rand'` with advanced state |
| Theorem spec paired with external-tool compatibility target (e.g., nauty) | Decoupled Soundness vs Compatibility (`hex-dev-full/HexGraphIso/SPEC/hex-graph-iso.md`) | Prove `iso_iff_canon_eq` over declarative `canonSpecKey` independently of nauty 2.9.3 conformance; share one refinement-code coordinate system without baking comparator assumptions into theorems |
| Cross-RNG benchmark generator port (GMP vs LCG) | Structural-Envelope `--check` Validation (`hex-dev-full/scripts/dev/validate_latticegen.py`) | Validate triangularity, size reduction, diagonal bit-length profiles (`<= 1`-bit float-vs-integer tolerance), block/circulant shapes, and modular sums (`h(1) = 0 mod q`) against committed golden manifest in CI |
| Combinatorial subset/minor enumeration shared with external oracle scripts | Explicit Enumeration-Order & Zero-Boundary Contract (`hex-dev-full/HexDeterminantalIdeal/SPEC/hex-determinantal-ideal.md`) | State colexicographic vs lexicographic order explicitly (`selectedColumnTuples r n` groups by last entry) and fix `r = 0` (`[#v[]]`, `0 x 0` det = `1`) by definition |

### Table 2: Intent-First (`phrasebook` Entry Point)

| User / Engineer Intent | Recommended Tool / Idiom | Actionable Recipe |
| :--- | :--- | :--- |
| Design a theorem statement resistant to vacuity | `@lean-specification` + `@counterexample-first-proving` | Verify preconditions are jointly satisfiable before handing to `prover` |
| Verify a required observable path in a refinement | Trace witness from a related initial pair | List the required trace independently, then check its observations and successor properties |
| Avoid over-concrete fixed-arity signatures | Collection/index abstraction (`List α`, `Fin n -> α`) | Prevents `FIDELITY-08` (`a0 a1 a2 a3` anti-pattern) |
| Eliminate silent `Option` fallbacks in specs/defs | Hex Fallback Discipline | Cite `helperOpt?_isSome_of_<precondition>` or audit emergency-value call sites |
| Scaffold unfinished work without corrupting benchmarks | Principle 7 ("Scaffolding applies only to proofs") | Leave `sorry` on proofs only; never commit wrong-complexity placeholder `def`s |
| Resolve contradiction flagged in `reports/` vs `SPEC/` | Reports do not override SPEC (`PLAN/Conventions.md`) | Align or roll back out-of-SPEC code; edit SPEC only for internal contradiction or mathematical impossibility |
| Gate `done_through >= 4` library completion | Headline Correctness Theorem Gate | Name one end-to-end headline theorem in per-library SPEC; justify every non-load-bearing lemma as API, checker, or regression guard |
| Isolate volatile Lean/internal APIs from downstream tactics | Single-Adapter Isolation (`HexReflect` <-> `Lean.Meta.Sym.Arith`) | Restrict direct imports to one adapter module, expose owned types/functions (`Hex.Reflect`), reference authoritative toolchain state instead of copying it, and pin a declaration audit |
| Dispatch representation-specific fast kernels without instance ambiguity | Explicit Lawful Plan-Value Dispatch (`hex-dev-full/HexPolyFast/SPEC/hex-poly-fast.md`) | Pass `MulPlan R` (`mul`, `square`, `slice`, erased equality/slice laws) explicitly; derive `Zero R` from the ring; audit consumers and switch call sites only where benchmarks cross over |
| Add deterministic bounded randomness for Las Vegas search | Pure Deterministic `Rand` Discipline (`hex-dev-full/HexBasic/Rand.lean`) | Thread `Rand` explicitly (`Rand -> Except RandError (alpha x Rand)`), bound retries by `fuel`, eliminate modulo bias via `c < t - t % bound`, and return advanced `rand'` on `.exhausted` |
| Keep Lean correctness theorems valid even if external compatibility target changes | Decouple Soundness from External-Comparator Compatibility (`hex-dev-full/HexGraphIso/SPEC/hex-graph-iso.md`) | Separate Requirement 1 (`canonSpecKey` Lean theorems) from Requirement 2 (pinned nauty 2.9.3 conformance); share refinement-code seeding across spec, checker, and search so codes remain comparable |
| Verify ported randomized benchmark generators in CI across mismatched RNGs | Structural-Envelope `--check` Validation (`hex-dev-full/scripts/dev/validate_latticegen.py`) | Run `--check` on committed matrices + `latticegen-golden.json`: check lower-triangular/size-reduced `ajtai` with `<= 1`-bit float-vs-exact profile tolerance, `[I,H;0,qI]` `q-ary`, circulant `ntru` (`h(1) = 0 mod q`), and `knapsack` unit blocks |
| Keep Lean subset/minor enumeration aligned with Python/external oracle scripts | Explicit Enumeration-Order Contract (`hex-dev-full/HexDeterminantalIdeal/SPEC/hex-determinantal-ideal.md`) | Document colexicographic ordering (`01, 02, 12, 03, 13, 23`) explicitly so Python `itertools.combinations` callers sort by reversed tuple; fix `r = 0` in the definition |

### Table 3: Error / Bottleneck-First (`errors` Entry Point)

| Symptom / Error / Bottleneck | Root Cause | Remediating Fix |
| :--- | :--- | :--- |
| Theorem proved trivially because hypotheses contradict | Missing non-vacuity witness (`Part 3`) | Add constructive `example` instantiating all hypotheses simultaneously |
| Downstream callers cannot compose concrete bit-packed signature | Representation leaked into `Prop` spec | Factor abstract algebraic interface and push bit-packing behind `@[csimp]` |
| Unclassified `none => fallback` masks invariant violations | Silent total wrapper over `Option` | Switch to `unreachable-by-pipeline-invariant` (with `isSome` lemma) or `audited-emergency-value` |
| Benchmark regression or weakened gate during incremental phase | Wrong-complexity placeholder `def` committed | Roll back phase per Principle 7 instead of weakening benchmarks |
| Research report cited to justify changing `SPEC/` to match code | Treating `reports/` as policy (`PLAN/Conventions.md`) | Roll back/align contradicting code; restrict SPEC edits to internal contradictions or impossibilities |
| Phase-4+ library has scattered lemmas with no end-to-end guarantee | Uncomposed intermediate lemmas blocking `done_through >= 4` | Consolidate around one headline correctness theorem in the theory companion; prune or justify uncomposed lemmas |
| Upstream Lean API churn breaks every tactic, or host `GoalM` loses state in nested `SymM.run` | Volatile internal imports leaked or concrete transformer stack fixed | Route all calls through one capability-polymorphic adapter (`HexReflect`), never copy `Sym.Arith.State`, ban private helpers, and keep one `SymM.run` at the standalone boundary |
| Competing `Mul` instances, `Zero` mismatch, or unused fast kernel with no caller win | Typeclass dispatch on `DensePoly` aliases or unbenchmarked kernel shipping | Pass explicit `MulPlan R` structure values, keep `DensePoly.mul` schoolbook over `[Add R] [Mul R]`, derive `Zero R` from `CommRing`, and gate each call-site switch on its own crossover benchmark |
| Modulo bias, replayed failing RNG stream, or hidden `IO`/global RNG in search | `next % bound`, discarding `rand'` on exhaustion, or monadic RNG state | Use rejection sampling (`c < t - t % bound`), return `.exhausted attempts rand'` carrying advanced state, prove `Rand.nat_lt`, and forbid `IO`/global RNG in consumer APIs |
| Correctness theorem invalidated when external comparator (e.g., nauty) changes, or search/checker codes mismatch | Comparator assumptions baked into Lean theorems, or divergent refinement-code seeding | Anchor theorems on declarative Lean spec (`canonSpecKey`), leave comparator agreement to conformance tests, and share one refinement-code seed (parent cell count) across spec, checker, and search |
| Cross-RNG generator CI fails on entry-for-entry diff or exact-power float boundary (`32^1.2 = 64`) | Comparing GMP RNG output against POSIX LCG, or ignoring float `pow` vs exact integer root rounding | Validate structural envelopes via `--check` against committed inputs/golden manifest instead of raw entries; assert explicit `<= 1`-bit profile tolerance (`int((2d-i)^1.2)` vs `floor((2d-i)^(6/5))`) |
| Oracle minor/subset order mismatches Lean output, or `r = 0` triggers special-case divergence | Python `itertools.combinations` emits lexicographic order while Lean emits colexicographic order; empty boundary left implicit | Declare ordering explicitly in SPEC (external oracles sort by reversed tuple) and fix `r = 0` (`selectedColumnTuples 0 n = [#v[]]`, `0 x 0` det = `1`) by definition (`hex-dev-full/HexDeterminantalIdeal/SPEC/hex-determinantal-ideal.md`) |

---

# Lean Specification Handbook

> **Layering note.** This file holds the deep content previously
> embedded in [`skills/lean-specification/SKILL.md`](../../skills/lean-specification/SKILL.md).
> The SKILL.md keeps the dispatch contract (Routing / Workflow /
> Recovery / Handoffs) + a parts index. This file holds the full
> encyclopaedia. Zero fidelity loss vs the pre-layering revision.

---

## Specification Structure

Every specification has three mandatory parts:

### Part 1: Requirement

Defines *what* needs to be proved and *why*.

```markdown
# Requirement: [REQ-YYYYMMDD-NNN]
## Status: [proposed / approved / implemented / merged]
## Priority: [P0-blocker / P1-critical / P2-important / P3-enhancement]

### Paper Claim
- Source: §[section] of project-tufte.tex
- Equation/Proposition: [reference]
- Quote: "[exact text from paper]"

### English Statement
"[Plain English translation of what the theorem asserts]"

### Preconditions
- [List of hypotheses the theorem needs]
- [Including type constraints, bounds, simplex membership]

### Domain
- Module: Project/[Module].lean
- Section: §[N]
- Related theorems: [existing theorems this depends on or extends]

### Acceptance Criteria
- [ ] `#print axioms` shows only standard axioms
- [ ] Statement matches the paper claim
- [ ] Not a duplicate of existing Mathlib/Tactics.lean result
- [ ] Proof closes without `sorry`
- [ ] `lake build` passes
```

### Part 2: Design

Defines *how* the theorem will be proved.

```markdown
# Design: [DES-YYYYMMDD-NNN] for [REQ-ID]

### Lean Signature
```lean
theorem [name] {params : Types}
    (hyp₁ : condition₁) (hyp₂ : condition₂) :
    conclusion := by
  sorry -- placeholder
```

### Proof Strategy
1. [High-level step 1 -- which tactic or approach]
2. [High-level step 2]
3. [High-level step 3]

### Tactic Candidates
| Step | Primary tactic | Fallback | Project custom tactic |
|---|---|---|---|
| 0 | grind | grind | grind |
| 1 | omega | linarith | proj_simplex **(DEPRECATED)** |
| 2 | nlinarith | ring | proj_lyapunov **(DEPRECATED)** |
| 3 | simp [lemma] | unfold + omega | proj_exhaust **(DEPRECATED -- prefer direct tactic calls)** |

### Dependencies
- Upstream lemmas: [from Tactics.lean or other modules]
- Upstream definitions: [structures, defs used in the statement]
- Upstream modules: [imports needed]

### Difficulty Assessment
- Estimated: [trivial / moderate / hard / research]
- Rationale: [why this difficulty level]
- Known obstacles: [any anticipated issues]

### Fallback Strategy
If the primary approach fails:
1. [Alternative proof strategy]
2. [Decomposition into sub-lemmas]
3. [Escalation criteria]
```

### Part 3: Documentation

Defines *what documentation* accompanies the theorem.

```markdown
# Documentation: [DOC-YYYYMMDD-NNN] for [REQ-ID]

### Docstring
```lean
/-- [Description of the mathematical content.
    Paper reference: §X.Y of project-tufte.tex.] -/
```

### Module Placement
- File: `Project/[Module].lean`
- Section: `§[N] [Section Title]`
- Position: After [preceding theorem name], before [following theorem name]

### Paper Update
- Appendix theorem count: [module] +1 → [new total]
- Total metrics: [new total lines / theorems / defs]
- Verification mapping table: [add row if new paper claim covered]

### Zettelkasten Notes
- Create: [[ZK-ID]] documenting the design rationale
- Link to: [[ZK-IDs]] of related patterns and insights

### Impact
- Downstream theorems enabled: [list]
- Paper coverage gap closed: [yes/no, which claim]
- New reusable lemma introduced: [yes/no]
```

## Specify transition-system correspondence

Name the two state types, their initial states, the shared observable labels,
and the relation between states. State which state properties the relation
preserves. If implementation steps are internal, define when the other system
may stutter or take several internal steps to match an observation. Record
termination, progress, fairness, and timing obligations separately when the
claim depends on them.

| Claim | Proof obligation |
| :--- | :--- |
| Executable decision agrees with a predicate | Prove both directions of `check x = true ↔ Spec x`. This compares decisions for one input. |
| Implementation preserves reference behavior | Relate initial states. For each implementation transition from related states, exhibit a reference transition with the same observable label and related successors. With the appropriate weak matching rule, this can establish inclusion of observable traces. |
| Two models are bisimilar | Relate initial states and prove matching steps in both directions for the same relation. Match successors under that relation at each step, including after branching. |

The following signatures express **strong** matching without extra dependencies.

```lean
set_option autoImplicit false

universe u v w

def MatchesSteps {A : Type u} {B : Type v} {Label : Type w}
    (stepA : A → Label → A → Prop) (stepB : B → Label → B → Prop)
    (rel : A → B → Prop) : Prop :=
  ∀ a b, rel a b → ∀ label a', stepA a label a' →
    ∃ b', stepB b label b' ∧ rel a' b'

def MatchesBothWays {A : Type u} {B : Type v} {Label : Type w}
    (stepA : A → Label → A → Prop) (stepB : B → Label → B → Prop)
    (rel : A → B → Prop) : Prop :=
  MatchesSteps stepA stepB rel ∧
    MatchesSteps stepB stepA (fun b a => rel a b)
```

For example, suppose a bounded queue may refuse work after reaching its limit,
while the reference queue always admits work. If refusal is observable, the
reference needs a permitted refusal under the stated condition for the forward
match. If the reference still admits work at that limit and the implementation
cannot, the reverse match fails. Relate the states using the queue contents and
limit relevant to the claim. Supply at least one initial related pair with an
executable transition.

A matching-step proof can pass when both systems omit a required path. A
transition from an unreachable state also leaves an initial-state claim
unverified. For each required observation or ordered sequence, freeze a
scenario ID, an allowed related initial pair, and the required final-state
properties before reading either model's transitions. Check the path from
that pair in both models. If a contract requires behavior from every
admissible initial state or branch, express that quantifier in the theorem.
For a required refusal, witness the observable denial and the resulting
state. For a forbidden trace, prove its exclusion under the stated
assumptions.

The [required trace exemplar](../../templates/core/examples/Template_RequiredTrace.lean)
checks two identical machines that can serve reads from an initially open
state. Their step correspondence holds, although withdrawal is disabled.
Enabling withdrawal gives a path that emits withdrawal followed by a
denied read and ends in a closed state.

Keep the finite scenario check beside the proof obligation. Declare the
required case identifiers independently of the runner. For each case, record
the initial conditions, ordered inputs, expected observable transitions and
resulting state properties. Compare the exact case set and the ordered
observations, including a successful case, a changed guard, and any relevant
interruption or retry. As negative controls, remove a required case and change a
transition label or outcome. Both changes should fail the comparison. Record
whether each observation came from an executable model, an emulator, or the
runtime. A finite replay supplies evidence for those cases. The theorem
supplies the quantified correspondence under its stated assumptions.

When checking a withdrawal, include the next read. The same withdrawal
label can conceal a successor that still allows access. This example
checks the authorization state immediately and then checks the read outcome.

```lean
set_option autoImplicit false

namespace ExampleAccess

inductive Event where
  | withdrawn | allowed | denied
  deriving DecidableEq

def withdraw (_ : Bool) : Event × Bool := (.withdrawn, false)

def withdrawWithoutUpdate (authorized : Bool) : Event × Bool :=
  (.withdrawn, authorized)

def read (authorized : Bool) : Event :=
  if authorized then .allowed else .denied

/-- The first visible event alone accepts the faulty transition. -/
example : (withdraw true).1 = (withdrawWithoutUpdate true).1 := rfl

/-- Equality of authorization states fails at the matched successors. -/
example : (withdraw true).2 ≠ (withdrawWithoutUpdate true).2 := by decide

/-- A follow-up observation distinguishes those successors. -/
example : read (withdraw true).2 = .denied ∧
    read (withdrawWithoutUpdate true).2 = .allowed := by decide

end ExampleAccess
```

For weak matching, define the finite sequence of silent steps allowed
around each visible step and identify which observers treat those steps as
silent. For a retry, observe effects such as a new commit alongside the
For weak matching, identify the observer that treats an internal step as
silent. Match a visible step with zero or more silent steps, the same
visible label, and zero or more silent steps. Match a silent step with
zero or more silent steps. Require related final states in both cases.
State divergence and progress requirements separately when relevant.
For a retry, observe effects such as a new commit alongside the
returned value when either is part of the claim. A byte-identical response
can follow a second commit.

## Specification Lifecycle

```
PROPOSED → [Φ reviews statement] → APPROVED → [Λ reviews design]
    → DESIGNED → [I_impl implements] → IMPLEMENTED
    → [Council reviews] → MERGED or REVISE
```

### State Transitions

| From | To | Condition | Agent |
|---|---|---|---|
| Proposed | Approved | Φ confirms statement matches paper; Σ confirms no axiom risks | Φ + Σ |
| Approved | Designed | Λ approves proof strategy and tactic selection | Λ |
| Designed | Implemented | Implementer completes proof, `lake build` passes | I_impl |
| Implemented | Merged | Council approves (voting protocol) | Full council |
| Implemented | Revise | Council finds issues (any 🔴 or majority 🟠) | Assigned member |
| Revise | Implemented | Fixes applied, retested | I_impl |

## Specification for Tactics

> **Note:** All `proj_*` custom tactics are DEPRECATED (0 cross-module uses). Prefer direct Mathlib tactics (`grind`, `omega`, `nlinarith`, `positivity`, etc.). This template is retained for historical reference only.

When designing a new tactic (use direct Mathlib names, not `proj_*` prefix):

```markdown
# Tactic Specification: [TAC-YYYYMMDD-NNN]
## Status: [proposed / designed / implemented / tested / deployed]

### Purpose
[What class of goals this tactic closes]

### Motivation
- Theorems that share this pattern: [list with theorem names]
- Current workaround: [existing tactic sequence being replaced]
- Improvement: [fewer steps / more readable / catches more cases]

### Cascade Design
| Priority | Sub-tactic | Handles |
|---|---|---|
| 1 | [first tactic] | [case description] |
| 2 | [second tactic] | [case description] |
| ... | ... | ... |
| N | throwError "[name]: all tactics failed" | Error case |

### Implementation
- Language: Lean 4 (Qq + Lean.Elab.Tactic.Meta)
- Location: Project/Tactics.lean §[next section number]
- Name: `proj_[descriptive_name]`

### Test Cases
```lean
-- Must pass:
example : [typical_goal_1] := by proj_[name]
example : [typical_goal_2] := by proj_[name]
-- Should fail gracefully:
-- example : [out_of_scope_goal] := by proj_[name]
```

### Review Criteria
- [ ] Cascade terminates (no infinite loops)
- [ ] Error messages name the failing tactic
- [ ] Does not shadow existing Mathlib tactics
- [ ] `#print axioms` clean on all test cases
- [ ] Performance: < 5s for typical Project goals
- [ ] Documented in lean-proof-review skill tactic table
- [ ] Documented in AGENT.md proof search strategy
```

## Specification for Definitions and Structures

```markdown
# Definition Specification: [DEF-YYYYMMDD-NNN]

### Lean Signature
```lean
structure [Name] where
  [fields]
```
-- or
```lean
def [name] {params} (args) : ReturnType := [body]
```

### Mathematical Meaning
[Plain English description of what this represents]

### Paper Reference
§[section], [equation/definition] in project-tufte.tex

### Naming Convention
- Structure → PascalCase
- Definition → camelCase
- Follows Project domain prefix convention

### Usage
- Used by theorems: [list]
- Used in modules: [list]

### Alternatives Considered
- [Alternative design 1 and why rejected]
- [Alternative design 2 and why rejected]
```

## Batch Specification (Multiple Related Theorems)

When specifying a group of related theorems (e.g., all lemmas for a paper section):

```markdown
# Batch Specification: [BATCH-YYYYMMDD-NNN]
## Paper Section: §[N] [Title]
## Module: Project/[Module].lean

### Coverage Plan
| Paper claim | REQ-ID | Status | Theorem name |
|---|---|---|---|
| Eq. (N) | REQ-...-001 | proposed | [name] |
| Prop. M | REQ-...-002 | proposed | [name] |
| Cor. K | REQ-...-003 | proposed | [name] |

### Dependency Order
[Which specs must be completed first]

### Parallelization
[Which specs can be implemented in parallel]

### Estimated Impact
- New theorems: [N]
- New definitions: [N]
- New lines: ~[N]
- Paper claims covered: [N]
```

## Integration with Council

| Specification event | Council action |
|---|---|
| Requirement proposed | Φ reviews English statement; Σ assesses axiom risk |
| Design proposed | Λ reviews tactic strategy; Ν checks for duplicates |
| Implementation complete | Full council review (Star topology RALPH) |
| Revision needed | Planner creates todos; assigned agent implements fixes |
| Specification merged | Ω updates AGENT.md metrics; DOC updates paper appendix |


## Specification Fidelity Gates (Checks 5--7) & Automated Defect Detection

Every specification and theorem statement must pass seven structural fidelity checks before sign-off:

1. **Check 1--4 (Core Soundness & Faithfulness):** Zero `sorry`/`admit`, zero unauthorized axioms, exact alignment between docstring claims and formal conclusion (`MISALIGNED_DOCSTRING` guard), and non-vacuous hypotheses.
2. **Check 5 (Necessity & Sufficiency `↔` Pairing -- `ONE_WAY_BOOL_CHECKER`):**
   - Whenever a module defines an executable `Bool`-returning checker `def checkX (...) : Bool`, the specification MUST require a bidirectional `↔` theorem (`checkX ... = true ↔ Spec ...`) or paired soundness (`checkX ... = true → Spec ...`) and completeness (`Spec ... → checkX ... = true` / negative witness `checkX ... = false`).
   - One-way soundness theorems alone are rejected because a constant-`false` function vacuously satisfies `checkX x = true → Spec x`.
3. **Check 6 (Precondition Tightness & Boundary Counterexample Witness):**
   - **`HYPOTHESIS_ECHO`:** The conclusion must not syntactically repeat a hypothesis binder type (or a trivial `And`/`Eq.symm` projection) closed by `exact h`, `assumption`, `⟨h1, h2⟩`, or `h.symm`.
   - **`REFLEXIVE_TAUTOLOGY`:** The conclusion must not be a literal `lhs = lhs` or `(a == b) = (a == b)` closed by `rfl`.
   - **`NAT_NONNEG_TRIVIALITY`:** Never state `0 ≤ e` or `e ≥ 0` over `Nat` expressions (such as `a - b ≥ 0` on `Nat`) as a theorem conclusion.
   - **`NAT_SUB_UNGUARDED`:** Every `Nat` subtraction `a - b` in a specification must be guarded by an explicit hypothesis `b ≤ a` (or `b < a`) unless saturating truncation at `0` is the explicit subject of the theorem.
   - **`UNUSED_VALUE_OR_UNDERSCORE_BINDER`:** Every value binder `(x : T)` and hypothesis binder `(h : P)` (including underscore-prefixed `(_h : P)`) must appear in the conclusion, another binder's type, or the proof body.
   - **Boundary Counterexample Witness:** Non-trivial precondition thresholds should be accompanied by an explicit boundary `example` or `lean_counterexample_search` witness demonstrating that dropping or weakening the guard falsifies the conclusion.
4. **Check 7 (100% Barrel Completeness & `Classical.choice`-Free Constructive Gate):**
   - Every `.lean` module in the library tree must be imported by the root barrel file so `Audit.axiomClosureAudit` inspects 100% of declarations.
   - First-order decidable theorems over `Nat`, `Int`, `Bool`, `Fin`, and `BitVec` must avoid accidental `Classical.choice` contamination (e.g. from `split` on `&&`); use `Bool.and_eq_true`, `decide_eq_true_eq`, `omega`, or `bv_decide`.

### Automated Detection Commands

```bash
# 1. Proof-skills static proof quality & 7-defect fidelity scan
python3 scripts/lean/proof_quality.py --lean-dir <ProjectDir> --output proof_quality.md

# 2. Deep-audit tautology and specification-baking scan
python3 scripts/lean/tautology_scan.py --corpus <ProjectDir>

# 3. Rust static abstract interpreter & specification lint suite
cargo test --manifest-path crates/lean-analyzer/Cargo.toml

# 4. MCP / lean-analysis proof fidelity audit (action: "proof_fidelity" or "census")
node tools/lean-lsp-mcp/bin/lean-rules.js <ProjectDir>
```

## Hex Fallback Discipline & Principle 7

### Fallback Discipline (`Option` Elimination)

Total wrappers that silently map `none => fallback` conceal pipeline invariant violations and turn structural bugs into plausible-looking wrong values. Every fallback handling a `none` branch in specified code must be explicitly classified into one of two categories:

1. **`unreachable-by-pipeline-invariant`:** The `none` branch cannot occur for inputs produced by the enclosing pipeline. Document the classification inline and cite the proof witness `helperOpt?_isSome_of_<precondition>` (proving the partial helper returns `some` under the pipeline precondition).
2. **`audited-emergency-value`:** The `none` branch is reachable at an explicit boundary (e.g., defensive totalization or error recovery) and returns a deliberate sentinel/emergency value. Record and audit every call site so downstream consumers cannot mistake the fallback for a nominal result.

**Prohibition:** Unclassified silent `none => fallback` total wrappers are banned. Either propagate `Option`/`Except`, prove unreachability via `helperOpt?_isSome_of_<precondition>`, or mark and audit the emergency-value call sites.

### Principle 7: Scaffolding Applies Only to Proofs

- **Proofs** may use incremental scaffolding (`sorry` placeholders, helper lemmas left open while targeting the hardest branch first).
- **Definitions (`def`)** must never be committed as wrong-complexity placeholder stubs (e.g., quadratic or exponential stand-ins meant to be replaced later).
- If a planned implementation cannot meet its target complexity or benchmark contract within the current phase, **roll back the phase** rather than committing placeholder `def`s or weakening benchmark gates.

### Reports Do Not Override SPEC (`PLAN/Conventions.md`)

- Files under `reports/` are **research outputs, not policy**.
- When a report identifies a contradiction between existing code and `SPEC/`, the default action is to **roll back or align the contradicting code** so it conforms to the SPEC.
- Editing `SPEC/` is strictly reserved for the narrow SPEC-immutability exception: fixing clauses that are **internally contradictory** or **mathematically impossible**, with explicit rationale in the PR description. Never edit SPEC merely to sanction existing out-of-SPEC code surfaced by a report.

### Headline Correctness Theorem Gate (Per-Library, `done_through >= 4`)

- Every library bumping `done_through` past Phase 4 must carry, in its theory companion, a **single headline correctness theorem** stating the end-to-end post-condition of its public API.
- The per-library `SPEC/` names that theorem (typically under `## Headline correctness theorem`) and lists the semantic clauses it must establish.
- Intermediate lemmas are admissible only when they are either:
  1. **load-bearing** for some proof of the headline theorem, or
  2. **independently justified** as public API, an executable checker, or a regression guard with stated rationale.
- Collections of intermediate lemmas that do not compose into the headline theorem are dead weight and **block the `done_through` bump**. Prioritize the headline theorem and its contributing obligations.

## Single-Adapter Isolation for Volatile Toolchain APIs (`HexReflect` ↔ `Lean.Meta.Sym.Arith`)

When a library builds on an unstable toolchain or compiler-internal API (for example, `Lean.Meta.Sym.Arith` during Lean's pending Grind copy-switch-delete migration), isolate that dependency behind a single adapter boundary so upstream churn touches one library instead of every downstream tactic.

1. **One importing library, owned public surface.** In `HexReflect/SPEC/hex-reflect.md`, `hex-reflect` (`HexReflect`, public namespace `Hex.Reflect`) is the **only** Hex library permitted to import `Lean.Meta.Sym.Arith`. Consumers depend only on `Hex.Reflect` types and functions. Even internal representation artifacts (such as `CommSemiring.ringId` pointing into `Ring.OfSemiring.Q`) stay inside the private adapter and are never exposed as capability claims.
2. **Do not duplicate parsers or authoritative state.** Lean owns canonicalization, algebraic classification, operation-expression caching, fixed ring/semiring recognition, and denotation. Hex owns the invocation-local atom environment, conversion to `Hex.MvPoly`, interpretation proofs, provider selection, conditions, and budgets. Do not copy `Sym.Arith.State` records or maintain a second classification cache or parser: store only the classification identity (e.g., `ringId` from `classify?`) and route `MonadRing`/`MonadCommRing` (and semiring) instances directly to Lean's `Sym.Arith.State` so `Functions.lean` caches stay authoritative.
3. **Capability-polymorphic public operations (no nested runs).** Define a concrete standalone alias (e.g., `abbrev ReflectM := StateRefT Hex.Reflect.State Lean.Meta.Sym.SymM`), but keep public operations polymorphic over the monad capabilities they actually use—never fix a transformer stack that blocks embedding inside a host monad such as Grind's `GoalM`. A standalone batch invokes `SymM.run` **exactly once** around the whole batch; a host/`GoalM` caller reuses the ambient `SymM` below `GoalM` and **never starts a nested `SymM.run`**.
4. **Separate phased state in types.** Encode lifecycle phases in an inductive type rather than unchecked Booleans—e.g., `Vars.growing (atoms : Array Lean.Expr) (index : AtomMap)` vs `Vars.sealed (n : Nat) (atoms : Array Lean.Expr) (size_eq : atoms.size = n)`. Restrict `MonadMkVar` to the growing-session API and require sealed state for `Fin n` operations.
5. **Pinned declaration audit & private-helper ban.** Record the exact toolchain tag and commit audited (e.g., `leanprover/lean4:v4.34.0-rc2`, `6a10ac8c22beadecabdbb0919c2b50214762f91d`). Treat module-visible declarations as *public but unstable*. Explicitly forbid private helpers (`getIsCharInst?`, `getNoZeroDivInst?`, `try*`, `checkInst`, `mk*Fn`, `denoteRingExprCore`, and internal reporting helpers).
6. **Boundary verification requirements.**
   - Standalone batch calls `SymM.run` once; a host adapter over a richer monad performs zero nested `SymM.run` calls.
   - Canonicalization (`Sym.instantiateMVarsS`, unresolved-mvar decline, `Sym.canon`) runs before classification, cache lookup, and reification.
   - Import/DAG checks (`scripts/check_dag.py`) confirm immediate dependencies are limited to the declared boundary (for `HexReflect`: `HexMvPoly` and `HexBasic` only) and no alternate parser or copied reifier is introduced.

## Explicit Lawful Plan-Value Dispatch & Benchmark-Gated Adoption (`hex-dev-full/HexPolyFast/SPEC/hex-poly-fast.md`)

When adding fast algorithms over representation aliases (`ZPoly`, `FpPoly` abbreviating `DensePoly`), keep the algebraic reference minimal and pass fast kernels explicitly as proof-carrying values rather than competing typeclass instances.

1. **Preserve the minimal quadratic reference.** `DensePoly.mul` stays schoolbook convolution over only `[Add R] [Mul R]`. Optimized routines (Karatsuba needing subtraction, Kronecker/NTT knowing coefficient representation) prove agreement against this single small reference instead of replacing it.
2. **Pass explicit `MulPlan R` values, never a typeclass.** `ZPoly` and `FpPoly` are abbreviations of `DensePoly` and cannot safely carry competing `Mul` instances. Define `structure MulPlan (R : Type u) [DecidableEq R] [Lean.Grind.CommRing R]` holding `mul`, `square`, `slice` (`lo len a b`) and erased agreement laws (`mul_eq`, `square_eq`, `coeff_slice`).
   - Derive `Zero R` from the commutative-ring structure rather than taking an independent `Zero R` parameter that could disagree with the ring's additive identity and break trimming or Karatsuba subtraction.
   - Proof fields erase at runtime, and explicit passing prevents a global integer or finite-field kernel choice from leaking into unrelated code or creating reverse DAG dependencies from generic algorithms (`hex-poly-fast`) to coefficient libraries (`hex-poly-z`, `hex-poly-fp`).
   - Generic theorems (`mulWith_eq`, `squareWith_eq`, `coeff_mulLow`) are short projections; dispatch thresholds, cached roots, scratch buffers, and chosen kernels stay absent from theorem statements.
3. **Benchmark-gated downstream adoption.** *"A fast kernel that no existing consumer selects is not a completed optimization."* Audit consumer hot paths (Hensel, finite-field, GFq, Berlekamp, Berlekamp-Zassenhaus) and change each call site **only** when its own benchmark crosses over. Retain the schoolbook/long-division/direct route where the plan loses (e.g., in `hex-poly-fast.md`, planned Karatsuba loses decisively on `Int` `TSeries.mulUpTo` at 4096 coefficients: `1.040 s` vs `102.388 ms`, and multipoint evaluation loses to Horner on `Int` through 1024 coefficients; cached `DivPlan` crosses between 256 and 512 on `Rat`).

## Pure Deterministic Las Vegas `Rand` Discipline (`hex-dev-full/HexBasic/Rand.lean`)

When a pure Lean algorithm needs seedable randomness for Las Vegas search, keep state threading explicit, bounded, unbiased, and separate from cryptographic or ideal-probability claims.

1. **Explicit pure state threading (`Rand -> Except RandError (α × Rand)`).** Every randomized function takes `Hex.Rand` (a `structure Rand where state : UInt64` driven by `splitmix64`) as an explicit argument and returns the advanced state—no monad, no `IO`, no global RNG. Randomness affects how long a search runs, never what result it returns.
2. **Rejection sampling without modulo bias.** For `bound > 0`, form a candidate `c` from `w := bound.log2 / 64 + 1` fresh 64-bit words (`Rand.words`), set `t := 1 <<< (64 * w)`, and accept `c % bound` only when `c < t - t % bound`. Reject the incomplete top interval rather than folding it in with `next % bound`, which introduces modulo bias. Prove range correctness (`Rand.nat_lt : Rand.nat r bound fuel = .ok (v, r') → v < bound`).
3. **Explicit fuel and resumable exhaustion.** `RandError` distinguishes `.zeroBound` from `.exhausted (attempts : Nat) (rand : Rand)`. On exhaustion, return the attempt count and the **advanced** generator state `rand'` so callers can resume rather than replay a failed stream—never emit a wrong answer or an unbounded loop.
4. **Honest contract boundary.** Document that `splitmix64` is deterministic, seedable, and non-cryptographic: a 64-bit state has at most `2^64` streams and cannot yield a uniform draw over an arbitrarily larger bound. Keep probability analyses in consumer SPECs on an ideal sampler; never transfer them to `Hex.Rand`. Pin known-answer `#guard` vectors (e.g., seeds `0`, `42`), replay (`seed 7`), `.zeroBound`, `.exhausted`, and multi-word bounds (`2 ^ 80`).

## Decouple Soundness from External-Comparator Compatibility (`hex-dev-full/HexGraphIso/SPEC/hex-graph-iso.md`)

When a verified library must match a pinned external tool (such as nauty 2.9.3), separate the mathematical correctness contract from external compatibility so Lean theorems stay durable even if the target tool changes.

1. **Two distinct requirements, never conflated.**
   - *Requirement 1 (Lean theorem surface):* internal mathematical correctness—e.g., `iso_iff_canon_eq : Isomorphic G H <-> canon G = canon H`, anchored on the declarative Lean definition `Nauty.canonSpecKey` (maximum leaf key of the unpruned tree).
   - *Requirement 2 (external compatibility specification):* conformance tests and source review verifying exact agreement of canonical forms and returned labels with pinned nauty 2.9.3. This is not a theorem about nauty.
2. **Zero comparator assumptions inside theorems.** Replacing the production search with any other search that computes the same declarative key leaves every Lean theorem true. A future release may intentionally swap the compatibility target without invalidating proofs.
3. **Share one coordinate system without coupling proofs.** The spec tree, certificate checker, and search all seed each child node's refinement code with the parent's recomputed cell count (matching nauty). Requirement 1 does not depend on that seeding choice, yet sharing it makes the search's recorded codes directly comparable with the checker's.

## Structural-Envelope `--check` Validation for Cross-RNG Benchmark Generators (`hex-dev-full/scripts/dev/validate_latticegen.py`)

When porting worst-case benchmark generators from a C/C++ reference library that uses a different RNG (e.g., fplll using GMP vs Lean ports using a committed POSIX LCG), entry-for-entry equality is impossible. Validate structural envelopes in CI instead.

1. **Committed inputs + golden manifest with `--check` mode.** Commit generated Lean matrices (`scripts/dev/lattice-matrices.jsonl`) and golden metadata (`scripts/dev/latticegen-golden.json`). Run `validate_latticegen.py` to regenerate the golden manifest and `validate_latticegen.py --check` in CI to assert invariants without mutating tracked files. When the external reference binary (`latticegen` in `HEX_ORACLE_CACHE`) is absent, still enforce all Lean structural checks and skip only the binary cross-check.
2. **Assert family-specific structural envelopes:**
   - *Triangularity & size reduction (`ajtai`/`gen_trg`, `d in [6, 8, 10, 12, 16, 20]`, `alpha = 1.2`):* square `d x d`, `|M[i][i]| >= 1`, strictly zero upper triangle, `2 * |M[i][j]| < |M[j][j]|` for `j < i`, and `|M[i][i]|.bit_length() <= prof[i]`.
   - *Block & circulant shapes:* `q-ary` (`k = d // 2`, `q >= 2`) matches `[I, H; 0, qI]` with `0 <= H[i][j] < q`; `ntru` (`2*param x 2*param`, `q >= 2`) matches `[I, Rot(h); 0, qI]` with `M[i][j] == M[0][d + ((j - d - i) % d)]`; `knapsack` (`d x (d + 1)`) has non-negative weights in column 0 and an identity block in columns `1..d`.
   - *Modular sum invariants:* `ntru` asserts `h(1) = sum(M[0][d + t] for t in range(d)) % q == 0`.
3. **Explicit `±1`-bit float-vs-integer profile tolerance.** Compare fplll's floating-point diagonal bit profile `int((2 * d - i) ** 1.2)` against Lean's exact integer root `floor((2 * d - i) ** (6 / 5))` (`_iroot(5, (2 * d - i) ** 6)`) and assert `abs(pf[i] - pe[i]) <= 1` explicitly to account for exact-power boundaries (e.g., `32^1.2 = 64`).

## Explicit Enumeration-Order Contract & Zero-Boundary Definition (`hex-dev-full/HexDeterminantalIdeal/SPEC/hex-determinantal-ideal.md`)

When a Lean specification enumerates combinatorial tuples (such as `r`-subsets of columns for determinantal minors) that external oracle scripts also generate, pin both the ordering convention and the empty boundary in the specification itself.

1. **Declare enumeration order explicitly.** `selectedColumnTuples r n` enumerates `r`-subsets in **colexicographic** order (grouped by last entry: `01, 02, 12, 03, 13, 23`), whereas Python's `itertools.combinations` emits **lexicographic** order. External oracle scripts must explicitly sort by reversed tuple to match Lean's output order instead of assuming default library order coincides.
2. **Fix zero-boundary cases by definition.** Set `selectedColumnTuples 0 n = [#v[]]` and define the `0 x 0` determinant as `1` directly in the spec rather than scattering ad-hoc `if r = 0` branches across implementation and checker code.
