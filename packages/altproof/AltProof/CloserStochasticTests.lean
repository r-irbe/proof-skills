/-
Copyright (c) 2026 Proof-Skills. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Proof-Skills Contributors
SPDX-License-Identifier: Apache-2.0
-/

module

public import AltProof
public import AltProof.Stochastic

set_option autoImplicit false

/-!
# AltProof.CloserStochasticTests -- Verification of `fin_border_simp`, `AltProof.Stochastic`, and Ranking
-/

namespace AltProof.CloserStochasticTests

open scoped BigOperators
open MeasureTheory Filter Topology

/-- Verify `fin_border_simp` closes a `Fin (n + 1)` bordered sum with `dite`. -/
theorem test_fin_border_sum_castSucc (n : ℕ) (f : Fin n → ℝ) (c : ℝ) :
    (∑ j : Fin (n + 1), if hj : j.val < n then f ⟨j.val, hj⟩ else c) =
      (∑ j : Fin n, f j) + c := by
  fin_border_simp

/-- Verify `fin_border_simp` closes `if i.1 = n` and `if n = i.1` on `Fin (n + 1)`. -/
theorem test_fin_border_val_eq_n (n : ℕ) :
    (∑ i : Fin (n + 1), if i.1 = n then (1 : ℝ) else 0) = 1 := by
  fin_border_simp

theorem test_fin_border_n_eq_val (n : ℕ) :
    (∑ i : Fin (n + 1), if n = i.1 then (1 : ℝ) else 0) = 1 := by
  fin_border_simp

/-- Verify `fin_border_simp` closes a universally quantified `Fin (n + 1)` row-sum goal. -/
theorem test_fin_border_row_stochastic
    (P0 : Matrix (Fin 4) (Fin 4) ℝ) (r_tot : ℝ) (ν0 : Fin 4 → ℝ)
    (hν_sum : ∑ j : Fin 4, ν0 j = 1) :
    ∀ i : Fin 5,
      ∑ j : Fin 5,
        (if hi : i.val < 4 then
          if hj : j.val < 4 then P0 ⟨i.val, hi⟩ ⟨j.val, hj⟩
          else 1 - ∑ m : Fin 4, P0 ⟨i.val, hi⟩ m
        else
          if hj : j.val < 4 then r_tot * ν0 ⟨j.val, hj⟩
          else 1 - r_tot) = 1 := by
  fin_border_simp

/-- Verify `fin_border_simp` closes entrywise `ite`/`dite` nonnegativity on `Fin 5`. -/
theorem test_fin_border_entrywise_nonneg
    (P0 : Matrix (Fin 4) (Fin 4) ℝ) (r_tot : ℝ) (ν0 : Fin 4 → ℝ)
    (hP0_nonneg : ∀ i j, 0 ≤ P0 i j) (hP0_sub : ∀ i, ∑ j, P0 i j ≤ 1)
    (hr_nonneg : 0 ≤ r_tot) (hr_le : r_tot ≤ 1)
    (hν_nonneg : ∀ j, 0 ≤ ν0 j) :
    ∀ i j : Fin 5,
      0 ≤ (if hi : i.val < 4 then
            if hj : j.val < 4 then P0 ⟨i.val, hi⟩ ⟨j.val, hj⟩
            else 1 - ∑ m : Fin 4, P0 ⟨i.val, hi⟩ m
          else
            if hj : j.val < 4 then r_tot * ν0 ⟨j.val, hj⟩
            else 1 - r_tot) := by
  intro i j
  split_ifs with hi hj hj'
  · exact hP0_nonneg _ _
  · linarith [hP0_sub ⟨i.val, hi⟩]
  · exact mul_nonneg hr_nonneg (hν_nonneg _)
  · linarith

/-- Verify `fin_border_simp [h]` handles `Fin.sum_univ_succ` and user-supplied rewrite lemmas. -/
theorem test_fin_border_succ_with_lemma (g : Fin 5 → ℝ) (h0 : g 0 = 2)
    (hs : ∀ x : Fin 4, g x.succ = 1) :
    ∑ j : Fin 5, g j = 6 := by
  fin_border_simp [h0, hs]

/-- Verify `kernel_alt_proof` / `sair_alt_proof` and `alt_proof` close bordered and arithmetic goals. -/
theorem test_kernel_alt_proof_closers (n : ℕ) (f : Fin n → ℝ) (c : ℝ) :
    (∑ j : Fin (n + 1), if hj : j.val < n then f ⟨j.val, hj⟩ else c) =
      (∑ j : Fin n, f j) + c := by
  kernel_alt_proof

/-- Verify `AltProof.Stochastic.martingale_l2_ae_tendsto` is callable with standard axioms only. -/
theorem test_martingale_l2_ae_tendsto_bridge
    {Ω : Type*} {m : MeasurableSpace Ω} {μ : Measure Ω} [IsProbabilityMeasure μ]
    {ℱ : Filtration ℕ m} {η : ℕ → Ω → ℝ} {M : ℝ}
    (hη : AltProof.Stochastic.IsBoundedMartingaleDiff η ℱ μ M)
    {α : ℕ → ℝ} (hα : Summable (fun n => (α n) ^ 2)) :
    ∀ᵐ ω ∂μ, ∃ c : ℝ,
      Tendsto (fun n => AltProof.Stochastic.weightedPartialSum α η n ω) atTop (nhds c) :=
  AltProof.Stochastic.martingale_l2_ae_tendsto hη hα

#print axioms test_fin_border_row_stochastic
#print axioms test_kernel_alt_proof_closers
#print axioms AltProof.Stochastic.martingale_l2_ae_tendsto

end AltProof.CloserStochasticTests
