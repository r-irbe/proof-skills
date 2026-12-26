---
name: "lean-specification-tables"
description: "Layer-1 fast 3-table lookup card auto-extracted from references/handbooks/lean-specification-handbook.md."
generated_from: "references/handbooks/lean-specification-handbook.md"
skill_ref: "skills/lean-specification/SKILL.md"
---

# `lean-specification` -- Fast 3-Table Lookup Card (Layer 1)

> Auto-generated from [`../handbooks/lean-specification-handbook.md`](../handbooks/lean-specification-handbook.md) by `scripts/lean/compile_handbook_tables.py`.
> Read this compact card first during interactive proving; open the Layer-2 handbook only when deep derivations or annexes are needed.

## 1. Goal-Shape -> Tactic / Template

| Goal / Term Shape | Primary Tactic / Law | Template / Notes |
| :--- | :--- | :--- |
| Informal claim `If X then Y` | 3-Part Spec (Preconditions, Postconditions, Witness) | Include explicit non-vacuity `example` / `exists ` witness |
| Arithmetic invariant over differences/ratios | Truncation-safe carrier selection | Guard `b <= a` on `Nat` or state over `Int` / `` / `` |
| Computable algorithm + algebraic theory | Abstraction-Concrete Duality spec | State `Prop` theorems on abstract `specFn`; link `fastFn` via `@[csimp]` |
| Total wrapper over partial `helperOpt?` | Hex Fallback Discipline | Classify as `unreachable-by-pipeline-invariant` or `audited-emergency-value`; never silent `none => fallback` |
| Library bumping `done_through >= 4` | Headline Correctness Theorem Gate | Single end-to-end headline theorem in theory companion; intermediate lemmas load-bearing or justified API/checker/guard |
| Consumer calling unstable toolchain/internal API (`Lean.Meta.Sym.Arith`) | Single-Adapter Isolation (`HexReflect` -> `Hex.Reflect`) | Confine imports to one adapter; keep public ops capability-polymorphic (standalone `SymM.run` once, host `GoalM` no nested run); phase-index growing vs sealed state |
| Fast kernels over abbreviation types (`ZPoly`, `FpPoly`) sharing generic algorithms | Explicit Lawful Plan-Value Dispatch (`MulPlan R`) | Keep reference `DensePoly.mul` quadratic over `[Add R] [Mul R]`; pass explicit `MulPlan R` values with erased laws (no typeclass, no extra `Zero R`); adopt downstream only after crossover benchmark |
| Deterministic randomized / Las Vegas search in pure Lean | Pure `Rand` threading + rejection sampling (`Hex.Rand`) | Signature `Rand -> Except RandError (alpha x Rand)` (no `IO`/monad/global RNG); reject `c >= t - t % bound`; return `.exhausted attempts rand'` with advanced state |
| Theorem spec paired with external-tool compatibility target (e.g., nauty) | Decoupled Soundness vs Compatibility (`hex-dev-full/HexGraphIso/SPEC/hex-graph-iso.md`) | Prove `iso_iff_canon_eq` over declarative `canonSpecKey` independently of nauty 2.9.3 conformance; share one refinement-code coordinate system without baking comparator assumptions into theorems |
| Cross-RNG benchmark generator port (GMP vs LCG) | Structural-Envelope `--check` Validation (`hex-dev-full/scripts/dev/validate_latticegen.py`) | Validate triangularity, size reduction, diagonal bit-length profiles (`<= 1`-bit float-vs-integer tolerance), block/circulant shapes, and modular sums (`h(1) = 0 mod q`) against committed golden manifest in CI |
| Combinatorial subset/minor enumeration shared with external oracle scripts | Explicit Enumeration-Order & Zero-Boundary Contract (`hex-dev-full/HexDeterminantalIdeal/SPEC/hex-determinantal-ideal.md`) | State colexicographic vs lexicographic order explicitly (`selectedColumnTuples r n` groups by last entry) and fix `r = 0` (`[#v[]]`, `0 x 0` det = `1`) by definition |

## 2. Intent -> Recipe Phrasebook

| Intent | Recommended Pattern / Tool | Recipe |
| :--- | :--- | :--- |
| Design a theorem statement resistant to vacuity | `@lean-specification` + `@counterexample-first-proving` | Verify preconditions are jointly satisfiable before handing to `prover` |
| Verify a required observable path in a refinement | Trace witness from a related initial pair | List the required trace independently, then check its observations and successor properties |
| Avoid over-concrete fixed-arity signatures | Collection/index abstraction (`List `, `Fin n -> `) | Prevents `FIDELITY-08` (`a0 a1 a2 a3` anti-pattern) |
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

## 3. Error / Bottleneck -> Fix

| Error / Bottleneck | Root Cause | Remediating Fix |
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
