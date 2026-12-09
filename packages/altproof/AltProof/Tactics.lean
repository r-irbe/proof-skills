/-
Copyright (c) 2026 Proof-Skills. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Proof-Skills Contributors
SPDX-License-Identifier: Apache-2.0
-/

module

public import AltProof.Core
public meta import AltProof.Core
public import AltProof.Closers
public import Mathlib.Tactic.LinearCombination

@[expose] public section

set_option autoImplicit false

/-!
# AltProof.Tactics -- Speculative Alternative-Proof & Elegance Meta-Tactics

Composes `AltProof.Core` (20-route advisor, `eqsat_rw`, `backchain`, `contra_direct`,
`kernel_decide` / `sair_decide`, `eval_nat%`, `preunfold%`, `swar_unroll%`) and
`AltProof.Closers` (`sum_congr_ring`, `calc_ring_sum`, `gcongr_pos`, `finset_nonneg`,
`finset_mono`, `convex_comb`, `markov_row_sum`, `matrix_pos`, `sup_norm_scale`,
`deriv_quot_ring`, and finite/norm bridge lemmas) into:

1. **`alt_proof` Meta-Tactic**: ordered automated reduction cascade.
2. **Speculative `elegance?` & `bfs_elegance?` Interactive Explorers**:
   AST feature detection, `withoutModifyingState` heartbeat profiling, `computeCostX10`
   ranking, and `TryThis` suggestion emission.

Production modules that only require non-interactive proof-body closers can import
`AltProof.Closers` directly without pulling in interactive advisor infrastructure.
-/

open Lean Meta Elab Tactic
open scoped BigOperators

namespace AltProof.Tactics

export AltProof.Core (
  Route
  routeTable
  CostWeights
  computeCostX10
  TwoAxisScore
  TwoAxisEval
  computeTwoAxisCostX10
  routesToJson
  GoalFeatures
  exprContainsConst
  extractExprFeatures
  extractGoalFeatures
  filterRelevantRoutes
  EqSatRule
  EqSatNode
  saturateEquality
  evalEqsatRw
  evalClosedNatExpr
  preunfoldExprWith
  buildUnrolledLoop
)

export AltProof.Closers (
  specializePointwiseHyps
  evalFinsetNonneg
  evalFinsetMono
  unpackContextAndHyps
  instantiateLocalForallEqsAndBounds
  evalConvexComb
  evalMarkovRowSum
  evalMatrixPos
  evalFinBorderSimp
  sup'_const_mul_of_nonneg
  fin_card_filter_Ico
  natAbs_le_div_of_cast_abs_le
  zero_sum_vecMul_l1_le_of_entry_floor
)

/-- `alt_proof`: ordered automated reduction cascade that attempts fast kernel-friendly
    closers (`rfl`, `assumption`, `bv_decide`, `decide`, `omega`, `ring`, `sum_congr_ring`,
    `calc_ring_sum`, `finset_nonneg`, `finset_mono`, `convex_comb`, `markov_row_sum`, `matrix_pos`,
    `fin_border_simp`, `sup_norm_scale`, `deriv_quot_ring`, `gcongr_pos`, `positivity`, `linarith`,
    `nlinarith`, `norm_num`, `eqsat_rw`, `contra_direct`, `backchain`, `aesop`). -/
syntax (name := altProofTactic) "alt_proof" : tactic

macro_rules
  | `(tactic| alt_proof) => `(tactic|
      first
      | rfl
      | assumption
      | bv_decide
      | decide
      | omega
      | (ring; done)
      | (sum_congr_ring; done)
      | (calc_ring_sum; done)
      | (finset_nonneg; done)
      | (finset_mono; done)
      | (convex_comb; done)
      | (markov_row_sum; done)
      | (matrix_pos; done)
      | (fin_border_simp; done)
      | (sup_norm_scale; done)
      | (deriv_quot_ring; done)
      | gcongr_pos
      | (positivity; done)
      | linarith
      | nlinarith
      | (norm_num; done)
      | (eqsat_rw; done)
      | (contra_direct; done)
      | backchain
      | (aesop; done))

/-- `kernel_alt_proof` / `sair_alt_proof`: strictly 3-axiom contest-safe variant of
    `alt_proof` (`no-grind`, zero `bv_decide` / `native_decide` / `Lean.ofReduceBool`). -/
syntax (name := kernelAltProofTactic) ("kernel_alt_proof" <|> "sair_alt_proof") : tactic

macro_rules
  | `(tactic| kernel_alt_proof) => `(tactic| sair_alt_proof)
  | `(tactic| sair_alt_proof) => `(tactic|
      first
      | rfl
      | assumption
      | kernel_decide
      | decide
      | omega
      | (ring; done)
      | (sum_congr_ring; done)
      | (calc_ring_sum; done)
      | (finset_nonneg; done)
      | (finset_mono; done)
      | (convex_comb; done)
      | (markov_row_sum; done)
      | (matrix_pos; done)
      | (fin_border_simp; done)
      | (sup_norm_scale; done)
      | (deriv_quot_ring; done)
      | gcongr_pos
      | (positivity; done)
      | linarith
      | nlinarith
      | (norm_num; done)
      | (eqsat_rw_sair; done)
      | (contra_direct; done)
      | backchain
      | (aesop; done))

/-- Result of speculatively probing a candidate tactic in `withoutModifyingState`. -/
structure CandidateResult where
  tacticSyntax : String
  heartbeats : Nat
  costX10 : Int
  exprSize : Nat := 0
deriving Inhabited, Repr

/-- Deterministic candidate comparator ranking by `(costX10, exprSize, heartbeats)` so
    fast closers tied on `costX10` prefer smaller elaborated `Expr` proof terms. -/
meta def compareCandidates (a b : (CandidateResult × TSyntax `tactic)) : Bool :=
  if a.1.costX10 != b.1.costX10 then a.1.costX10 < b.1.costX10
  else if a.1.exprSize != b.1.exprSize then a.1.exprSize < b.1.exprSize
  else a.1.heartbeats < b.1.heartbeats

/-- Run `tacStx` on the active goal with recovery disabled. Accept it only if
    it closes that goal and all subgoals it creates. Restore the caller's proof state.
    Measure exact kernel/elaborator heartbeats via `IO.getNumHeartbeats` and proof-term
    AST size via `Expr.numObjs` inside a fresh `withCurrHeartbeats` window. -/
meta def tryCandidateCloser (tacName : String) (tacStx : Syntax) (steps : Nat := 1) : TacticM (Option CandidateResult) := do
  withCurrHeartbeats <| withoutModifyingState <| withoutRecover <| focus do
    try
      let goal ← getMainGoal
      let hbStart ← IO.getNumHeartbeats
      evalTactic tacStx
      let rem ← getUnsolvedGoals
      if rem.isEmpty then
        let hbEnd ← IO.getNumHeartbeats
        let hbDelta := hbEnd - hbStart
        let kUnits := hbDelta / 1000
        let cost := computeCostX10 steps 0 false kUnits
        let prf ← instantiateMVars (mkMVar goal)
        let exprNodes ← prf.numObjs
        return some { tacticSyntax := tacName, heartbeats := hbDelta, costX10 := cost, exprSize := exprNodes }
      else
        return none
    catch _ =>
      return none

/-- Bounded depth-$D$ ($D \le 3$) in-kernel `withoutModifyingState` Best-First Search.
    When `contestSafe` is true, substitutes `kernel_alt_proof` for `alt_proof` (zero
    `bv_decide`, zero `grind`, zero `native_decide`). -/
meta def tryBfsCandidateClosers (feats : GoalFeatures) (contestSafe : Bool := false) :
    TacticM (Array (CandidateResult × TSyntax `tactic)) := do
  let leafName := if contestSafe then "kernel_alt_proof" else "alt_proof"
  let mut bfsCandidates : List (Nat × String × TacticM (TSyntax `tactic)) := [
    (2, s!"intros; {leafName}",
      if contestSafe then `(tactic| (intros; kernel_alt_proof)) else `(tactic| (intros; alt_proof))),
    (2, s!"constructor <;> {leafName}",
      if contestSafe then `(tactic| (constructor <;> kernel_alt_proof)) else `(tactic| (constructor <;> alt_proof)))
  ]
  if feats.hasNegOrContra then
    bfsCandidates := bfsCandidates ++ [
      (2, "contra_direct", `(tactic| contra_direct)),
      (2, s!"push Not; {leafName}",
        if contestSafe then `(tactic| (push Not; kernel_alt_proof)) else `(tactic| (push Not; alt_proof))),
      (3, s!"intros; push Not; {leafName}",
        if contestSafe then `(tactic| (intros; push Not; kernel_alt_proof)) else `(tactic| (intros; push Not; alt_proof)))
    ]
  if feats.hasFinsetSum then
    bfsCandidates := bfsCandidates ++ [
      (2, "intros; sum_congr_ring", `(tactic| (intros; sum_congr_ring))),
      (2, "intros; calc_ring_sum", `(tactic| (intros; calc_ring_sum))),
      (2, "intros; finset_mono", `(tactic| (intros; finset_mono))),
      (2, "intros; finset_nonneg", `(tactic| (intros; finset_nonneg))),
      (2, "intros; fin_border_simp", `(tactic| (intros; fin_border_simp)))
    ]
  bfsCandidates := bfsCandidates ++ [
    (2, s!"norm_cast; {leafName}",
      if contestSafe then `(tactic| (norm_cast; kernel_alt_proof)) else `(tactic| (norm_cast; alt_proof))),
    (2, "push_cast; ring", `(tactic| (push_cast; ring))),
    (2, "field_simp; ring", `(tactic| (field_simp; ring))),
    (3, s!"intros; constructor <;> {leafName}",
      if contestSafe then `(tactic| (intros; constructor <;> kernel_alt_proof)) else `(tactic| (intros; constructor <;> alt_proof)))
  ]
  let mut successes : Array (CandidateResult × TSyntax `tactic) := #[]
  for (depth, name, mkStx) in bfsCandidates do
    let tacStx ← mkStx
    if let some res ← tryCandidateCloser name tacStx (steps := depth) then
      successes := successes.push (res, tacStx)
  return successes.qsort compareCandidates

/-- `bfs_elegance?`: Bounded depth-$D$ ($D \le 3$) in-kernel `withoutModifyingState` Best-First
    Search explorer. -/
syntax (name := bfsEleganceTactic) "bfs_elegance?" : tactic

/-- `elegance?`: AST-aware speculative route & tactic explorer. -/
syntax (name := eleganceTactic) "elegance?" : tactic

/-- On a finite-sum equality, try to expose which local balances yield the result.
Inspect at most three recent, spellable equalities and try at most nine signed
pairs. This is a readability preference, not part of the heartbeat ranking. -/
private meta def tryNamedSumBalance : TacticM (Option (TSyntax `tactic)) := withMainContext do
  let target ← instantiateMVars (← (← getMainGoal).getType)
  unless target.consumeMData.isAppOfArity ``Eq 3 && (extractExprFeatures target).hasFinsetSum do
    return none
  let lctx ← getLCtx
  let mut names : Array Name := #[]
  for decl in lctx do
    if !decl.isImplementationDetail && !decl.userName.isInaccessibleUserName &&
        (lctx.findFromUserName? decl.userName).any (fun visible => visible.fvarId == decl.fvarId) &&
        (← instantiateMVars decl.type).consumeMData.isAppOfArity ``Eq 3 then
      names := (#[decl.userName] ++ names).extract 0 3
  for i in [:names.size] do
    for j in [i+1:names.size] do
      let a := mkIdent names[i]!
      let b := mkIdent names[j]!
      let candidates ← #[
        `(tactic| linear_combination $b:ident - $a:ident),
        `(tactic| linear_combination $a:ident - $b:ident),
        `(tactic| linear_combination $b:ident + $a:ident)].mapM id
      for candidate in candidates do
        let result ← withTheReader Core.Context ({ · with maxHeartbeats := 2000000 }) do
          tryCandidateCloser "named sum balance" candidate
        if result.isSome then return some candidate
  return none

@[tactic eleganceTactic, tactic bfsEleganceTactic]
meta def evalElegance : Tactic := fun stx =>
  withTheReader Core.Context ({ · with maxHeartbeats := 0 }) do
    let goal ← getMainGoal
    let hasSiblings := (← getUnsolvedGoals).length > 1
    let addSuggestion (candidate : TSyntax `tactic) : TacticM Unit := do
      let suggestion ← if hasSiblings then `(tactic| focus $candidate:tactic) else pure candidate
      Tactic.TryThis.addSuggestion stx suggestion (origSpan? := some stx)
    -- A replayable local hypothesis needs no feature extraction or tactic search.
    let direct ← withTheReader Core.Context ({ · with maxHeartbeats := 2000000 }) do
      tryCandidateCloser "assumption" (← `(tactic| assumption))
    if direct.isSome then
      addSuggestion (← `(tactic| assumption))
      return
    if let some balance ← tryNamedSumBalance then
      addSuggestion balance
      return
    let target ← instantiateMVars (← goal.getType)
    let targetStr := toString (← ppExpr target)
    let feats ← extractGoalFeatures goal
    let relRoutes := filterRelevantRoutes feats
    logInfo m!"[AltProof.elegance?] Active Goal: {targetStr}"
    logInfo m!"[AltProof.elegance?] AST Features: finsetSum={feats.hasFinsetSum}, abs={feats.hasAbs}, iteDecide={feats.hasIteOrDecide}, natInt={feats.hasNatArith}, bitVec={feats.hasBitVec}, eq={feats.hasEquality}, neg={feats.hasNegOrContra}"
    logInfo m!"[AltProof.elegance?] Relevant Routes ({relRoutes.length}/{routeTable.length}):"
    for r in relRoutes do
      logInfo m!"  * [{r.family}] {r.id}: {r.rewriteHint} ({r.costHint})"

    let runBoundedProbe (name : String) (tacStx : Syntax) (steps : Nat := 1) : TacticM (Option CandidateResult) :=
      withTheReader Core.Context ({ · with maxHeartbeats := 200000000 }) do
        tryCandidateCloser name tacStx (steps := steps)

    let bitVecCandidates : List (String × TacticM (TSyntax `tactic)) :=
      if feats.hasBitVec then [("bv_decide", `(tactic| bv_decide))] else []
    let eqCandidates : List (String × TacticM (TSyntax `tactic)) :=
      if feats.hasEquality then [("eqsat_rw", `(tactic| eqsat_rw))] else []
    let candidates : List (String × TacticM (TSyntax `tactic)) := bitVecCandidates ++ [
      ("rfl", `(tactic| rfl)),
      ("assumption", `(tactic| assumption)),
      ("kernel_decide", `(tactic| kernel_decide)),
      ("grind_close", `(tactic| grind_close)),
      ("simp_all", `(tactic| (simp_all; done))),
      ("norm_cast", `(tactic| (norm_cast; done))),
      ("backchain", `(tactic| backchain)),
      ("contra_direct", `(tactic| contra_direct)),
      ("decide", `(tactic| decide)),
      ("omega", `(tactic| omega)),
      ("ring", `(tactic| ring))
    ] ++ eqCandidates ++ [
      ("sum_congr_ring", `(tactic| sum_congr_ring)),
      ("calc_ring_sum", `(tactic| calc_ring_sum)),
      ("finset_nonneg", `(tactic| finset_nonneg)),
      ("finset_mono", `(tactic| finset_mono)),
      ("convex_comb", `(tactic| convex_comb)),
      ("markov_row_sum", `(tactic| markov_row_sum)),
      ("matrix_pos", `(tactic| matrix_pos)),
      ("fin_border_simp", `(tactic| fin_border_simp)),
      ("sup_norm_scale", `(tactic| sup_norm_scale)),
      ("deriv_quot_ring", `(tactic| deriv_quot_ring)),
      ("gcongr_pos", `(tactic| gcongr_pos)),
      ("positivity", `(tactic| positivity)),
      ("linarith", `(tactic| linarith)),
      ("nlinarith", `(tactic| nlinarith)),
      ("norm_num", `(tactic| norm_num)),
      ("aesop", `(tactic| aesop))
    ]
    let mut successes : Array (CandidateResult × TSyntax `tactic) := #[]
    for (name, mkStx) in candidates do
      let tacStx ← mkStx
      if let some res ← runBoundedProbe name tacStx (steps := 1) then
        successes := successes.push (res, tacStx)

    let sorted := successes.qsort compareCandidates

    if h : 0 < sorted.size then
      let (best, bestStx) := sorted[0]
      logInfo m!"[AltProof.elegance?] Speculative Closers ({sorted.size} succeeded): best = `{best.tacticSyntax}` (costX10={best.costX10}, exprSize={best.exprSize}, heartbeats={best.heartbeats})"
      for (c, _) in sorted do
        logInfo m!"  + `{c.tacticSyntax}`: exprSize={c.exprSize}, heartbeats={c.heartbeats}, costX10={c.costX10}"
      addSuggestion bestStx
    else
      let bfsSorted ← withTheReader Core.Context ({ · with maxHeartbeats := 400000000 }) do
        tryBfsCandidateClosers feats
      if hBfs : 0 < bfsSorted.size then
        let (bestBfs, bestBfsStx) := bfsSorted[0]
        logInfo m!"[AltProof.elegance?] Depth<=3 In-Kernel BFS Closers ({bfsSorted.size} succeeded): best = `{bestBfs.tacticSyntax}` (costX10={bestBfs.costX10}, exprSize={bestBfs.exprSize}, heartbeats={bestBfs.heartbeats})"
        for (c, _) in bfsSorted do
          logInfo m!"  + [BFS] `{c.tacticSyntax}`: exprSize={c.exprSize}, heartbeats={c.heartbeats}, costX10={c.costX10}"
        addSuggestion bestBfsStx
      else
        logInfo m!"[AltProof.elegance?] Goal requires multi-step decomposition (0 single-step or depth<=3 BFS closers succeeded)."

/-- `sair_elegance?` / `kernel_elegance?`: strictly 3-axiom contest-safe variant of `elegance?`
    (`no-grind`, zero `Lean.ofReduceBool` / `bv_decide` / `native_decide`). Probes only 3-axiom
    clean closers including `kernel_decide`, `eqsat_rw_sair`, `tryNamedSumBalance`, and
    contest-safe BFS (`kernel_alt_proof`), emitting ranked `TryThis` suggestions. -/
syntax (name := sairEleganceTactic) ("sair_elegance?" <|> "kernel_elegance?") : tactic

@[tactic sairEleganceTactic]
meta def evalSairElegance : Tactic := fun stx =>
  withTheReader Core.Context ({ · with maxHeartbeats := 0 }) do
    let goal ← getMainGoal
    let hasSiblings := (← getUnsolvedGoals).length > 1
    let addSuggestion (candidate : TSyntax `tactic) : TacticM Unit := do
      let suggestion ← if hasSiblings then `(tactic| focus $candidate:tactic) else pure candidate
      Tactic.TryThis.addSuggestion stx suggestion (origSpan? := some stx)
    -- A replayable local hypothesis needs no feature extraction or tactic search.
    let direct ← withTheReader Core.Context ({ · with maxHeartbeats := 2000000 }) do
      tryCandidateCloser "assumption" (← `(tactic| assumption))
    if direct.isSome then
      addSuggestion (← `(tactic| assumption))
      return
    if let some balance ← tryNamedSumBalance then
      addSuggestion balance
      return
    let feats ← extractGoalFeatures goal
    let runBoundedProbe (name : String) (tacStx : Syntax) : TacticM (Option CandidateResult) :=
      withTheReader Core.Context ({ · with maxHeartbeats := 200000000 }) do
        tryCandidateCloser name tacStx (steps := 1)
    let eqCandidates : List (String × TacticM (TSyntax `tactic)) :=
      if feats.hasEquality then [("eqsat_rw_sair", `(tactic| eqsat_rw_sair))] else []
    let candidates : List (String × TacticM (TSyntax `tactic)) := [
      ("rfl", `(tactic| rfl)),
      ("assumption", `(tactic| assumption)),
      ("kernel_decide", `(tactic| kernel_decide)),
      ("simp_all", `(tactic| (simp_all; done))),
      ("norm_cast", `(tactic| (norm_cast; done))),
      ("backchain", `(tactic| backchain)),
      ("contra_direct", `(tactic| contra_direct)),
      ("decide", `(tactic| decide)),
      ("omega", `(tactic| omega)),
      ("ring", `(tactic| ring))
    ] ++ eqCandidates ++ [
      ("sum_congr_ring", `(tactic| sum_congr_ring)),
      ("calc_ring_sum", `(tactic| calc_ring_sum)),
      ("finset_nonneg", `(tactic| finset_nonneg)),
      ("finset_mono", `(tactic| finset_mono)),
      ("convex_comb", `(tactic| convex_comb)),
      ("markov_row_sum", `(tactic| markov_row_sum)),
      ("matrix_pos", `(tactic| matrix_pos)),
      ("fin_border_simp", `(tactic| fin_border_simp)),
      ("sup_norm_scale", `(tactic| sup_norm_scale)),
      ("deriv_quot_ring", `(tactic| deriv_quot_ring)),
      ("gcongr_pos", `(tactic| gcongr_pos)),
      ("positivity", `(tactic| positivity)),
      ("linarith", `(tactic| linarith)),
      ("nlinarith", `(tactic| nlinarith)),
      ("norm_num", `(tactic| norm_num)),
      ("aesop", `(tactic| aesop))
    ]
    let mut successes : Array (CandidateResult × TSyntax `tactic) := #[]
    for (name, mkStx) in candidates do
      let tacStx ← mkStx
      if let some res ← runBoundedProbe name tacStx then
        successes := successes.push (res, tacStx)
    let sorted := successes.qsort compareCandidates
    if h : 0 < sorted.size then
      let (best, bestStx) := sorted[0]
      logInfo m!"[AltProof.sair_elegance?] Contest-safe closers ({sorted.size} succeeded): best = `{best.tacticSyntax}` (costX10={best.costX10}, exprSize={best.exprSize}, heartbeats={best.heartbeats})"
      addSuggestion bestStx
    else
      let bfsSorted ← withTheReader Core.Context ({ · with maxHeartbeats := 400000000 }) do
        tryBfsCandidateClosers feats (contestSafe := true)
      if hBfs : 0 < bfsSorted.size then
        let (bestBfs, bestBfsStx) := bfsSorted[0]
        logInfo m!"[AltProof.sair_elegance?] Depth<=3 Contest-Safe BFS ({bfsSorted.size} succeeded): best = `{bestBfs.tacticSyntax}` (costX10={bestBfs.costX10}, exprSize={bestBfs.exprSize}, heartbeats={bestBfs.heartbeats})"
        addSuggestion bestBfsStx
      else
        logInfo m!"[AltProof.sair_elegance?] No single-step or depth<=3 contest-safe closer succeeded (`no-grind`, 3-axiom filter active)."

end AltProof.Tactics

namespace AltProof

export AltProof.Tactics (
  Route
  routeTable
  CostWeights
  computeCostX10
  TwoAxisScore
  TwoAxisEval
  computeTwoAxisCostX10
  routesToJson
  GoalFeatures
  exprContainsConst
  extractExprFeatures
  extractGoalFeatures
  filterRelevantRoutes
  EqSatRule
  EqSatNode
  saturateEquality
  evalEqsatRw
  evalClosedNatExpr
  preunfoldExprWith
  buildUnrolledLoop
  specializePointwiseHyps
  evalFinsetNonneg
  evalFinsetMono
  unpackContextAndHyps
  instantiateLocalForallEqsAndBounds
  evalConvexComb
  evalMarkovRowSum
  evalMatrixPos
  evalFinBorderSimp
  sup'_const_mul_of_nonneg
  fin_card_filter_Ico
  natAbs_le_div_of_cast_abs_le
  zero_sum_vecMul_l1_le_of_entry_floor
  CandidateResult
  compareCandidates
  tryCandidateCloser
  tryBfsCandidateClosers
  evalElegance
  evalSairElegance
)

end AltProof
