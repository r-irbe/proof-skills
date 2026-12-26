---
name: "lean-proof-tables"
description: "Layer-1 fast 3-table lookup card auto-extracted from references/handbooks/lean-proof-handbook.md."
generated_from: "references/handbooks/lean-proof-handbook.md"
skill_ref: "skills/lean-proof/SKILL.md"
---

# `lean-proof` -- Fast 3-Table Lookup Card (Layer 1)

> Auto-generated from [`../handbooks/lean-proof-handbook.md`](../handbooks/lean-proof-handbook.md) by `scripts/lean/compile_handbook_tables.py`.
> Read this compact card first during interactive proving; open the Layer-2 handbook only when deep derivations or annexes are needed.

## 1. Goal-Shape -> Tactic / Template

| Goal / Term Shape | Primary Tactic / Law | Template / Notes |
| :--- | :--- | :--- |
| Definitional or closed finite equality `lhs = rhs` | `rfl` / `decide` / `norm_num` | `simp only [...]` |
| Linear `Nat` / `Int` inequality or equality | `omega` | `zify [h_le] at *; omega` |
| Polynomial identity over `[CommRing R]` | `ring` | `field_simp [hne]; ring` |
| Real / rational linear inequality | `linarith` | `nlinarith [sq_nonneg ...]` |
| Strict / weak sign bound `0 <= e` or `0 < e` | `positivity` | `linarith` |
| Quantified / inductive data structure goal | `induction x with ...` | `fun_induction f x` |
| Concrete characteristic-`p` identity (e.g., `(1 : ZMod64 2) + 1 = 0`) | `apply ext_toNat; simp only [toNat_mul, toNat_add, toNat_ofNat]; decide` | `omega` (after `toNat_*` reduction) |
| Extensible multi-handler tactic (`kw`) | `syntax &"kw" : tactic` + 4-way outcome dispatch | Reverse-registration catch-all + `@[no_fallback]` trap + per-call `optConfig` |
| Proof-carrying `ExtTreeMap` structure (`MvPoly`) invariant & `DecidableEq` | `terms.get? m = some c` / `forall m, terms.get? m != some 0` + `toList_inj` | Type binders explicitly; compare `toList` + proof irrelevance instead of derived `BEq` or `Vector.compare` |
| Closed or computational algebraic equality (`charPoly A = p`) via certificate tactic | Dual-mode tactic (`char_poly` vs `char_poly A`, `hex-dev-full/HexCharPoly/SPEC/hex-char-poly.md`) | Bare form closes goal in either orientation; argument form introduces `poly` and `charPoly_eq` |

## 2. Intent -> Recipe Phrasebook

| Intent | Recommended Pattern / Tool | Recipe |
| :--- | :--- | :--- |
| Inspect live tactic state without `lake build` | `lean_goal(filePath, line, col, target: "tactic")` | Never insert `trace_state` into `.lean` files |
| Get ranked alternative proof candidates | `lean_goal(filePath, line, col, target: "altproof")` | Queries AltProof/kernel advisor |
| Unpack nested existential & conjunctive hypothesis `h` | `rcases h with x, hx1, hx2` | Or `obtain x, hx := h` |
| Chain multi-step equality and inequality calculation | `calc a = b := by ... _ <= c := by ...` | Isolates each step's heartbeat budget |
| Discharge routine propositional + simp subgoal | `aesop` or `grind` | Prefer explicit `simp only` when fast |
| Promote `@[simp]` lemma to `@[simp, grind =]` safely | Verify bare `Eq`/`Iff`, non-`dite` LHS head, no binder-only/wrapper-erased/dropped-data params | Leave `Array.getD`, `let`-wrapped, `ofFn`, and reducible `GFq p n h` junk lemmas `@[simp]`-only |
| Match `DensePoly` lemma across `Semiring.natCast` vs canonical instance path | General explicit-zero-hyp lemma or `have h := ...` with goal instances | `*_semiring` / `*_ring` silently miss canonical `NatCast`/`Mul` terms |
| Register extensible tactic handler safely | `@[no_fallback]` trap + `notApplicable`/`declined`/`success`/`failure` + `addClosedProof` | Emit via `mkAuxLemma` synchronously with async off and no reuse |
| Write proof-field invariant & `DecidableEq` on `ExtTreeMap`-backed structure | Explicit `terms.get? m = some c` (or `forall m, terms.get? m != some 0`) + `toList_inj` | Avoid `terms[m]?` (stuck `GetElem?` mvar), derived `BEq`, `deriving DecidableEq`, and `Vector.compare` |
| Support both goal-closing and hypothesis-introducing modes in one certificate tactic | Dual-mode tactic (`char_poly` vs `char_poly A`) | Bare `char_poly` closes `charPoly A = p` (either orientation); `char_poly A` introduces `poly` and `charPoly_eq` into local context |

## 3. Error / Bottleneck -> Fix

| Error / Bottleneck | Root Cause | Remediating Fix |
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
