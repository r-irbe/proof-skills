---
name: lean-proof-handbook
description: Reference handbook for @lean-proof.
extracted_from: skills/lean-proof/SKILL.md
---

# lean-proof

> ⚠️ **MANDATORY** (hot-tier): the gates in §Behavioural rules and the Persist
> step in §Workflow are enforced by the proving agent itself, by `@lean-proof-review`
> downstream, and by the automated CI and enforcement gates (`check_conformance.py`,
> `apm.yml`, and `@lean-enforcement`).
> Skipping Persist = incomplete, regardless of artefact quality.

## Routing

- **USE FOR:** writing Lean 4 proofs one tactic at a time with `done`-driven diagnostics; resolving errors in syntax → type → unsolved-goals → linter
  order; planning `sorry` placeholders so the hardest case is attacked first; cleaning a working proof into its minimal form; recovering from `motive is
  not type correct` via generalise-then-instantiate.
- **DO NOT USE FOR:** reviewing or auditing existing proofs (use `@lean-proof-review`); project-level QA orchestration (use `@lean-quality-engine`);
  minimising a failing proof into a bug-report MWE (use `@lean-mwe`); searching Mathlib or exploring tactics in the abstract (use `@lean-research`);
  writing or revising the theorem statement itself (use `@lean-specification`); repairing the Lean toolchain or `lake env` (use `@lean-setup`).
- **TRIGGERS:** prove, tactic, sorry, unsolved goals, motive is not type correct.

## Behavioural rules (G-*)

- **G-1** (MUST): The skill MUST write exactly one tactic, then verify the proof state via `lean-lsp` MCP (`lean_goal` with `{"filePath": "...", "line": L,
  "col": C, "target": "filtered"}` and `lean_diagnostics` with `{"filePath": "..."}`), before writing the next. The skill MUST NOT write exploratory
  `trace_state` probes to disk when live LSP goal inspection is available. [Trace: AC-01]
- **G-2** (MUST): The skill MUST use `done` to surface unsolved goals whenever an active proof has expected next steps. [Trace: AC-02]
- **G-3** (MUST): Errors MUST be addressed in the order syntax → type → unsolved goals → linter. A lower-priority diagnostic MUST NOT be touched while a
  higher-priority one is open in the same file. [Trace: AC-03]
- **G-4** (MUST): When an "unsolved goals" error appears on a `by` or `=>` line alongside a tactic error on a later line, the tactic error MUST be fixed
  first. [Trace: AC-04]
- **G-5** (MUST NOT): The skill MUST NOT write further tactics after any unresolved error. [Trace: AC-05]
- **G-6** (MUST): When working a target theorem, the skill MUST go directly to that theorem and MAY leave dependent helper lemmas as `sorry`. [Trace: AC-06]
- **G-7** (SHOULD): Within a case split, the skill SHOULD `sorry` the easy branches and prove the hardest branch first. Multi-goal states MUST be isolated
  using focus blocks (`.` or bullet) or explicit `case` tags. [Trace: AC-07]
- **G-8** (MUST): After a proof closes, the skill MUST attempt cleanup (combine rewrites, test whether `simp` subsumes earlier steps) before declaring the
  proof done. [Trace: AC-08]
- **G-9** (SHOULD): On `motive is not type correct` or analogous dependent-type rewrite failure, the skill SHOULD apply the generalise-then-instantiate
  pattern (`suffices ∀ s, ...` + `convert`) rather than fighting the rewrite. [Trace: AC-09]
- **G-10** (MUST NOT): The skill MUST NOT declare a proof complete while any `sorry` or error diagnostic remains in the closed term. [Trace: AC-10]
- **G-11** (MUST): The skill MUST persist (commit + state-tracker tick) before handing off to `@lean-proof-review`. [Trace: AC-11]
- **G-12** (MUST): When using search tactics (`exact?`, `apply?`, `simp?`, `grind?`, `aesop?`), the skill MUST harvest the suggested script via LSP code
  actions or diagnostic messages and substitute the concrete proof script immediately. Bare search tactics MUST NOT remain in committed code. [Trace:
  AC-12]
- **G-13** (MUST NOT): The skill MUST NOT reference inaccessible hygienic variables (`x✝`, `h✝`) directly by name in tactic code. The skill MUST use
  `rename_i` or bind them explicitly with `intro` / `rcases`. [Trace: AC-13]
- **G-14** (MUST NOT): Anti-unbundling in simplification. The skill MUST NOT apply `simp` lemmas that unbundle structured morphisms into bare function
  evaluations (`.toFun`, `.val`, `coe_fn`) unless explicitly required by a target signature, as unbundling destroys algebraic typeclass inference
  downstream. [Trace: AC-14]
- **G-15** (MUST): Closed term reversion for specification boundaries. When exporting a proof across subpackage boundaries or connecting to a specification
  card, the skill MUST clear auxiliary local definitions and revert free variables into a closed Pi-type signature matching the target card (mirroring
  `p2m_exact_reverting`). [Trace: AC-15]
- **G-16** (SHOULD): Show horizons on multi-step rewrites. When rewriting complex nested terms, the skill SHOULD wrap subterm equivalences in `show <lhs> =
  <rhs> by <tactic>` to enforce local elaboration horizons and eliminate higher-order matching ambiguity. [Trace: AC-16]

## Workflow

1. **Discover** [discover] -- read the target theorem, locate its spec via `lean_lookup_symbol` (`{"symbol": "..."}`), list open `sorry`s and existing
   diagnostics via `lean_diagnostics` (`{"filePath": "..."}`, which also runs the Rust/WASM `lean-analyzer` static abstract interpretation engine for
   `NatSubTruncation`, `NatDivModByZero`, Zone DBM `decreasing_by` synthesis, Octagon conservation `±x_i ± x_j <= c`, Bourdoncle WTO loop widening, and
   trace partitioning certificates). Confirm `lake env lean` resolves (else hand back to `@lean-setup`).
2. **Plan** [discover] -- pick the target theorem (not a helper lemma); within it, pick the hardest case. If the theorem statement is newly authored or
   suspect, run `lean_counterexample_search` (`{"filePath": "...", "theoremName": "...", "strategy": "dense"}`) for Galois-guided hypothesis domain pruning
   (`analyzeHeaderHypothesisDomains` / `pruneHeaderNatDomain`) and Plausible falsification in an isolated scratch file before investing tactic budget.
   Query `lean_goal` (`{"filePath": "...", "line": L, "target": "altproof"}`) for ranked tactic and route advice. STOP if confidence < 80 % on overall
   strategy and hand off to `@lean-research`.
3. **Execute** [execute] -- write one tactic at a time, gated on `lean_goal` (`{"filePath": "...", "line": L, "col": C, "target": "filtered"}`, 1-indexed
   line/col inside the `by` block) and `lean_diagnostics`. Use `lean_goal(target: "term")` on `_` holes to inspect expected subterm types, and `lean_exec`
   (`{"code": "#check ..."}`) for fast stdin probes. Honour the error-priority order (G-3, G-4). Apply generalise-then-instantiate (G-9) if a rewrite hits
   the motive trap.
4. **Verify** [validate] -- re-read `lean_diagnostics` on the closed proof; run `lean-rules` (`node tools/lean-lsp-mcp/bin/lean-rules.js`) and `pi-lens`
   (`pilens_ast_grep_search`, `pilens_diagnostics`) as sub-second structural pre-checks before `lake build` to check anti-pattern rules
   (`lean-no-bare-simp-final`, `lean-no-dagger-var-ref`, `lean-no-sorry`); cleanup pass (G-8); confirm no `sorry` or error remains (G-10) and verify trust
   closure with `lean_axiom_closure` (`{"symbol": "...", "module": "..."}`). Max 3 cleanup attempts before escalating.
5. **Persist** [persist] *(MANDATORY)* -- commit the proof, update the state tracker, tick `tasks.md`, and (if a recurring pattern surfaced)
   emit a fleeting note via `@lean-zettelkasten`. **Skipping Persist = incomplete.**

## Recovery & STOP

- Same error class fails ×3 attempts → STOP, escalate to human or hand off to `@lean-mwe` to isolate the failure.
- Scope drift (edit outside the target theorem, its helper lemmas, or its imports) → immediate STOP, re-anchor on the target.
- Confidence < 80 % on tactic strategy → STOP and hand off to `@lean-research`.
- Context degradation signals (≥2 from AGENTS.md -- repeated tactic, ignored prior diagnostic, persona drift) → recommend a fresh session and re-anchor the
  theorem.

## Handoffs

- **Predecessors / successors**: see FM `handoffs`. Typical inbound: `@lean-setup` confirms toolchain; `@lean-specification`
  supplies the theorem; `@lean-research` supplies tactic strategy. Typical outbound: `@lean-proof-review` audits; `@lean-mwe` if stuck;
  `@lean-zettelkasten` records the pattern.
- **Source spec**: `specs/lean/proof/requirements.md` -- every G-rule traces to an AC there.

## Common failure modes

> AI agents commonly: write 3-5 tactics before reading diagnostics; chase a
> linter warning while an unsolved-goals error is open; fill helper-lemma
> `sorry`s before touching the target theorem; declare success while a
> `sorry` remains; fight `motive is not type correct` with more `rw` instead
> of generalising; keep retrying `rw` with "pattern not found" on goals whose
> summand contains a non-reducible type synonym or a semireducible definition
> -- the matcher runs below default transparency and cannot unfold these.
> Switch to `simp only` with the exact lemma list, then `exact` the residual
> identity; bare commutation lemmas loop as simp lemmas, so supply them as
> terms instead. Probe the actual goal shape with live LSP `goal`, never by
> polluting source files with `trace_state` or `sorry` placeholders. Never
> attempt to name hygienic dagger variables (`x✝`) directly without `rename_i`;
> never leave bare `exact?` or `simp?` un-expanded. Full registry:
> `GUARDRAILS.md §Agent failure taxonomy`.
- Porting proofs to mathlib master (module system): check `references/mathlib-module-system-notes.md` first - notation propagation, instance sealing, and
  positional-implicit failures each look like unrelated bugs.

## `@[simp]` -> `@[simp, grind =]` Promotion Failure Taxonomy & `Lean.Grind` Traps

Empirical rules from `hex-dev-full/.claude/skills/hex-lean-mathlib-boundary/SKILL.md`:

- **`dite`-headed LHS -> WHNF panic (keep `@[simp]`-only).** `@[grind =]` requires a non-forbidden application head. A lemma whose LHS head unfolds to a
  `dite` (canonically `Array.getD`, which reduces to `dite` over `Array.getInternal`) fails with `invalid pattern, (non-forbidden) application expected`
  followed by a WHNF panic (hard build crash). Plain `def`-headed LHSs (`coeff`, `size`, `support`) and `Option.getD` promote cleanly.
- **`let`-wrapped conclusions -> non-bare `Eq` (keep `@[simp]`-only).** A statement like `let m := Tlo * ctx.p'; m.toNat = ...` is rejected with
  `invalid E-matching equality theorem, conclusion must be an equality`. Leave `@[simp]`-only; `↔` (Iff) IS accepted when the LHS strictly reduces.
- **Uninstantiable E-matching patterns (keep `@[simp]`-only).** `grind =` rejects `invalid pattern(s) ... theorem parameters cannot be instantiated` when:
  - Parameters appear only under a binder (`ofFn (fun b => ...)` or `fun i => s[sigma[i]]`); projections like `i.val` in a `Fin.mk` index instantiate fine.
  - Parameters survive only inside a reducible type wrapper (`GFq p n h` unfolds to `GFqField.FiniteField (modulus h) ...`, collapsing `(0 : GFq p n h)⁻¹ = 0`
    to parameter-free `@OfNat.ofNat ... 0` where opaque `modulus h` blocks solving `n`/`h`). Non-reducible wrappers (e.g., `GF2n n ...`) keep params and pass.
  - A *data* parameter is dropped from the LHS pattern (e.g., `p_odd_nat (ctx : MontCtx p) : p.toNat % 2 = 1`); dropped *proof* parameters are tolerated.
- **`Lean.Grind` characteristic trap.** `grind` knows `Lean.Grind.CommRing` axioms (`x + 0 = x`, `0 * x = 0`), NOT characteristic `p` (it fails on
  `(1 : ZMod64 2) + 1 = 0`). Route concrete char-`p` identities through canonical residues: `apply ZMod64.ext_toNat; simp only [toNat_mul, toNat_add,
  toNat_ofNat]; decide` (or `omega`), since `toNat_*` are `@[simp, grind =]`.
- **`*_semiring` / `*_ring` instance-path mismatch.** Lemmas declared under `attribute [local instance 1100] Semiring.natCast` (e.g.,
  `DensePoly.coeff_derivative_semiring`, `coeff_add_semiring`, `coeff_sub_ring`) carry `Lean.Grind.Semiring`-derived `NatCast`/`Mul` paths that silently fail
  to match canonical `NatCast`/`Mul` goal terms ("unused" / "did not find pattern"). Use the general lemma with an explicit zero hypothesis (e.g.,
  `coeff_derivative f n (Lean.Grind.Semiring.mul_zero _)`) or bind a defeq `have` stated with the goal's instances before rewriting.

## Hex Extensible Tactic Dispatch

When authoring extensible, multi-backend tactics (where domain packages register specialized closers under a shared tactic keyword):

1. **Non-reserved keyword atom.** Declare tactic syntax using `syntax &"kw" : tactic` rather than a bare reserved string token so identifiers named `kw` remain usable in user code and downstream modules.
2. **`@[no_fallback]` handler trap + reverse-registration catch-all.** Mark internal/trap handlers with `@[no_fallback]` so dispatch errors surface cleanly instead of silently looping or shadowing. Resolve registered handlers in reverse registration order (most recently registered handler runs first) with a single explicit catch-all at the base of the dispatch stack.
3. **4-way outcome protocol.** Distinguish handler outcomes explicitly rather than collapsing them to `Bool` or untyped exceptions:
   - `notApplicable` -- goal shape is outside this handler's domain; continue dispatch to the next handler.
   - `declined` -- goal is in domain, but heuristic/budget/precondition declined to handle it; continue dispatch (preserving decline reason).
   - `success` -- handler produced a verified proof closing the goal; stop dispatch.
   - `failure` -- handler committed to the goal and hit a genuine proof/verification error; surface the diagnostic instead of swallowing it silently.
4. **Per-call `optConfig`.** Accept an optional configuration block per invocation (`optConfig`) so callers can override timeouts, budgets, or backend flags locally without mutating global options.
5. **Synchronous `addClosedProof` via `mkAuxLemma`.** Materialize emitted proofs synchronously through `addClosedProof` using `mkAuxLemma` with async elaboration disabled (`Elab.async` off) and lemma reuse disabled (no cache/reuse across distinct proof obligations) so kernel checking runs deterministically before the tactic returns `success`.

## Proof-Carrying Structure Traps (`GetElem?` Metavariable & `toList_inj` `DecidableEq`)

Empirical rules from `hex-dev-full/HexMvPoly/SPEC/hex-mv-poly.md`:

- **`GetElem?` metavariable trap in proof fields.** When defining a canonical proof-carrying map structure (e.g., `MvPoly` holding `terms : Std.ExtTreeMap (Mono n) R cmp`), do **not** write `nonzero : ∀ m c, terms[m]? = some c → c ≠ 0`. With untyped `m`/`c`, the `GetElem?` instance is stuck on a metavariable and the declaration fails to elaborate. Instead type the binders explicitly and call `get?` directly:
  - `nonzero : ∀ (m : Mono n) (c : R), terms.get? m = some c → c ≠ 0`, or the simpler equivalent invariant
  - `nonzero : ∀ m, terms.get? m ≠ some 0`.
- **`toList_inj` `DecidableEq` trap (avoid derived `BEq` / `deriving DecidableEq` / `Vector.compare`).** `deriving DecidableEq` fails on structures carrying a `Prop` field (`nonzero`). Implement `DecidableEq` by comparing the ordered term lists (`toList`) under `[DecidableEq R]`, recovering backing-map equality via `Std.ExtTreeMap.toList_inj`, and closing the structure equality by proof irrelevance. Do **not** delegate to the map's derived `BEq`, which routes through a separate implementation whose module-boundary reduction must not enter the certificate path. Likewise, `Mono n = Vector Nat n` wraps `Array`: `Array.instDecidableEq` delegates its nonempty case to a non-`@[expose]` helper (stalling `decide`/`rfl` downstream under module mode), and direct `Vector.compare` delegates to unexposed `Array.compareLex` -- so route equality and named `lex` comparisons through exposed `List` operations (`List.compareLex compare a.toList b.toList` + `Vector.compareLex_eq_compareLex_toList`).

## See also

- This `SKILL.md` is the canonical v2 proof-writing contract for this package.
- [`../../references/lean4-lsp-proof-protocol.md`](../protocols/lean4-lsp-proof-protocol.md) -- interactive LSP proof loop, suggestion harvesting, and
  hygiene protocol.
- [`../../references/lean4-lsp-guide.md`](../protocols/lean4-lsp-guide.md) -- comprehensive Lean 4 Language Server Protocol guide.
- [`../lean-build/SKILL.md`](../../skills/lean-build/SKILL.md) -- project compilation and build diagnostics.
- [`../../templates/Template_ProofStrategy.md`](../../templates/packs/domain-starters/Template_ProofStrategy.md) -- proof methodology cheat sheet.
- [`../../templates/Template_AltProofTactics.md`](../../templates/core/Template_AltProofTactics.md) -- speculative `alt_proof` / `elegance?` meta-tactics and
  finite-simplex closers.
- [`../../references/lean4-proof-strategy.md`](../protocols/lean4-proof-strategy.md) -- one-step-at-a-time, error priority, hardest case first.
- [`../../references/lean4-tactic-hierarchy.md`](../protocols/lean4-tactic-hierarchy.md) -- tactic priority table.


---
## Goal-Shape Templates (templates)

| Goal Shape | First-Choice Tactic | Fallback Tactic |
| :--- | :--- | :--- |
| Definitional or closed finite equality `lhs = rhs` | `rfl` / `decide` / `norm_num` | `simp only [...]` |
| Linear `Nat` / `Int` inequality or equality | `omega` | `zify [h_le] at *; omega` |
| Polynomial identity over `[CommRing R]` | `ring` | `field_simp [hne]; ring` |
| Real / rational linear inequality | `linarith` | `nlinarith [sq_nonneg ...]` |
| Strict / weak sign bound `0 ≤ e` or `0 < e` | `positivity` | `linarith` |
| Quantified / inductive data structure goal | `induction x with ...` | `fun_induction f x` |
| Concrete characteristic-`p` identity (e.g., `(1 : ZMod64 2) + 1 = 0`) | `apply ext_toNat; simp only [toNat_mul, toNat_add, toNat_ofNat]; decide` | `omega` (after `toNat_*` reduction) |
| Extensible multi-handler tactic (`kw`) | `syntax &"kw" : tactic` + 4-way outcome dispatch | Reverse-registration catch-all + `@[no_fallback]` trap + per-call `optConfig` |
| Proof-carrying `ExtTreeMap` structure (`MvPoly`) invariant & `DecidableEq` | `terms.get? m = some c` / `forall m, terms.get? m != some 0` + `toList_inj` | Type binders explicitly; compare `toList` + proof irrelevance instead of derived `BEq` or `Vector.compare` |
| Closed or computational algebraic equality (`charPoly A = p`) via certificate tactic | Dual-mode tactic (`char_poly` vs `char_poly A`, `hex-dev-full/HexCharPoly/SPEC/hex-char-poly.md`) | Bare form closes goal in either orientation; argument form introduces `poly` and `charPoly_eq` |

## Intent-to-Tactic Phrasebook (phrasebook)

| Proving Intent | Canonical Action (`lean-lsp` + Lean 4) | Notes |
| :--- | :--- | :--- |
| Inspect live tactic state without `lake build` | `lean_goal(filePath, line, col, target: "tactic")` | Never insert `trace_state` into `.lean` files |
| Get ranked alternative proof candidates | `lean_goal(filePath, line, col, target: "altproof")` | Queries AltProof/kernel advisor |
| Unpack nested existential & conjunctive hypothesis `h` | `rcases h with ⟨x, hx1, hx2⟩` | Or `obtain ⟨x, hx⟩ := h` |
| Chain multi-step equality and inequality calculation | `calc a = b := by ... _ <= c := by ...` | Isolates each step's heartbeat budget |
| Discharge routine propositional + simp subgoal | `aesop` or `grind` | Prefer explicit `simp only` when fast |
| Promote `@[simp]` lemma to `@[simp, grind =]` safely | Verify bare `Eq`/`Iff`, non-`dite` LHS head, no binder-only/wrapper-erased/dropped-data params | Leave `Array.getD`, `let`-wrapped, `ofFn`, and reducible `GFq p n h` junk lemmas `@[simp]`-only |
| Match `DensePoly` lemma across `Semiring.natCast` vs canonical instance path | General explicit-zero-hyp lemma or `have h := ...` with goal instances | `*_semiring` / `*_ring` silently miss canonical `NatCast`/`Mul` terms |
| Register extensible tactic handler safely | `@[no_fallback]` trap + `notApplicable`/`declined`/`success`/`failure` + `addClosedProof` | Emit via `mkAuxLemma` synchronously with async off and no reuse |
| Write proof-field invariant & `DecidableEq` on `ExtTreeMap`-backed structure | Explicit `terms.get? m = some c` (or `forall m, terms.get? m != some 0`) + `toList_inj` | Avoid `terms[m]?` (stuck `GetElem?` mvar), derived `BEq`, `deriving DecidableEq`, and `Vector.compare` |
| Support both goal-closing and hypothesis-introducing modes in one certificate tactic | Dual-mode tactic (`char_poly` vs `char_poly A`) | Bare `char_poly` closes `charPoly A = p` (either orientation); `char_poly A` introduces `poly` and `charPoly_eq` into local context |

## Error-to-Fix Table (errors)

| Compiler / LSP Error | Priority | Deterministic Fix |
| :--- | :--- | :--- |
| `unknown identifier` | P1 | Check spelling/imports via `lean_search(source: "code")` |
| `type mismatch` | P2 | Inspect expected vs actual types via `lean_goal(target: "term")`; insert cast or `congrArg` |
| `failed to synthesize instance` | P3 | Check missing `[Fintype]` / `[DecidableEq]` binder or `open Classical in` |
| `motive is not type correct` | P4 | Generalize index expression `generalize hx : e = x` before `cases`/`induction` |
| `unsolved goals` | P5 | Inspect remaining subgoals via `lean_goal` and close each branch explicitly |
| `invalid pattern, (non-forbidden) application expected` + WHNF panic under `@[grind =]` | P2 | LHS head unfolds to `dite` (e.g., `Array.getD`); revert to plain `@[simp]`-only |
| `invalid E-matching equality theorem, conclusion must be an equality` | P2 | Conclusion is `let`-wrapped (non-bare `Eq`); keep `@[simp]`-only (`Iff` is allowed) |
| `invalid pattern(s) ... theorem parameters cannot be instantiated` | P2 | Param only under binder (`ofFn (fun ...)`), reducible wrapper (`GFq p n h`), or dropped data arg; keep `@[simp]`-only |
| `grind` fails on concrete char-`p` fact or `*_semiring` lemma silently unused | P3 | Route char-`p` via `ext_toNat; simp only [toNat_*]; decide`; replace `*_semiring` with explicit-zero-hyp lemma or defeq `have` |
| Extensible tactic shadows identifier, swallows errors, or checks proof asynchronously | P2 | Use non-reserved `syntax &"kw" : tactic`, 4-way outcome protocol, `@[no_fallback]` trap, and synchronous `addClosedProof` (`mkAuxLemma`, async off, no reuse) |
| `GetElem?` instance stuck on metavariable in `terms[m]? = some c` proof field | P3 | Replace bracket indexing with `terms.get? m = some c` (typed `(m : Mono n) (c : R)`) or `forall m, terms.get? m != some 0` (`hex-mv-poly.md`) |
| `deriving DecidableEq` fails on proof-field structure, or `decide`/`rfl` stalls downstream | P3 | Compare ordered `toList` under `[DecidableEq R]`, apply `Std.ExtTreeMap.toList_inj` + proof irrelevance; avoid derived `BEq`, `Array.instDecidableEq`, and `Vector.compare` |
| Certificate tactic only matches one equality orientation or cannot compute-and-introduce a witness | P5 | Provide dual-mode syntax (`char_poly` closing `charPoly A = p` in either orientation, `char_poly A` introducing `poly` and `charPoly_eq`; `hex-dev-full/HexCharPoly/SPEC/hex-char-poly.md`) |
