/-
Copyright (c) 2026 Proof-Skills. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Proof-Skills Contributors
SPDX-License-Identifier: Apache-2.0
-/

module

public import Mathlib.Probability.Martingale.Basic
public import Mathlib.Probability.Martingale.Convergence
public import Mathlib.Tactic.Linarith
public import Mathlib.Tactic.Ring

@[expose] public section

set_option autoImplicit false

/-!
# AltProof.Stochastic -- Martingale-Difference L^2 -> L^1 -> Doob Convergence Bridge

Provides `martingale_l2_ae_tendsto` (and supporting orthogonality / variance / L^1 bounds)
isolated in its own library target (`AltProofStochastic`) so `AltProof.Closers` and
`AltProof` remain lightweight (~3,603 modules).
-/

open scoped ENNReal NNReal MeasureTheory
open MeasureTheory Filter Topology

namespace AltProof.Stochastic

/-- Bounded martingale-difference sequence with respect to filtration `ℱ` and measure `μ`:
    each increment `η n` is `ℱ (n + 1)`-strongly measurable, `μ`-integrable, conditionally
    centered (`μ[η n | ℱ n] =ᵐ[μ] 0`), and almost surely bounded by `M ≥ 0`. -/
structure IsBoundedMartingaleDiff {Ω : Type*} {m : MeasurableSpace Ω}
    (η : ℕ → Ω → ℝ) (ℱ : Filtration ℕ m) (μ : Measure Ω) (M : ℝ) : Prop where
  measurable_succ : ∀ n, StronglyMeasurable[ℱ (n + 1)] (η n)
  integrable      : ∀ n, Integrable (η n) μ
  cond_zero       : ∀ n, μ[η n | ℱ n] =ᵐ[μ] 0
  bounded         : ∀ n, ∀ᵐ ω ∂μ, |η n ω| ≤ M
  M_nonneg        : 0 ≤ M

/-- Deterministic weighted partial sum `∑_{k < n} α k * η k ω`. -/
def weightedPartialSum {Ω : Type*} (α : ℕ → ℝ) (η : ℕ → Ω → ℝ) (n : ℕ) (ω : Ω) : ℝ :=
  ∑ k ∈ Finset.range n, α k * η k ω

private theorem weightedPartialSum_succ {Ω : Type*}
    (α : ℕ → ℝ) (η : ℕ → Ω → ℝ) (n : ℕ) (ω : Ω) :
    weightedPartialSum α η (n + 1) ω = weightedPartialSum α η n ω + α n * η n ω := by
  unfold weightedPartialSum
  rw [Finset.sum_range_succ]

private theorem weightedPartialSum_zero {Ω : Type*}
    (α : ℕ → ℝ) (η : ℕ → Ω → ℝ) (ω : Ω) :
    weightedPartialSum α η 0 ω = 0 := by
  unfold weightedPartialSum
  rw [Finset.range_zero, Finset.sum_empty]

private theorem sq_alpha_mul_eta_le {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} {M : ℝ}
    (h : IsBoundedMartingaleDiff η ℱ μ M) (α : ℕ → ℝ) (n : ℕ) :
    ∀ᵐ ω ∂μ, (α n * η n ω) ^ 2 ≤ (α n) ^ 2 * M ^ 2 := by
  filter_upwards [h.bounded n] with ω hω
  rw [mul_pow, ← sq_abs (η n ω)]
  exact mul_le_mul_of_nonneg_left
    (pow_le_pow_left₀ (abs_nonneg _) hω 2) (sq_nonneg _)

private theorem abs_weightedPartialSum_le {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} {M : ℝ}
    (h : IsBoundedMartingaleDiff η ℱ μ M) (α : ℕ → ℝ) (n : ℕ) :
    ∀ᵐ ω ∂μ, |weightedPartialSum α η n ω| ≤ (∑ k ∈ Finset.range n, |α k|) * M := by
  induction n with
  | zero =>
    filter_upwards with ω
    simp [weightedPartialSum_zero]
  | succ k ih =>
    have hInc : ∀ᵐ ω ∂μ, |α k * η k ω| ≤ |α k| * M := by
      filter_upwards [h.bounded k] with ω hω
      rw [abs_mul]
      exact mul_le_mul_of_nonneg_left hω (abs_nonneg _)
    filter_upwards [ih, hInc] with ω hS hI
    rw [weightedPartialSum_succ, Finset.sum_range_succ, add_mul]
    exact (abs_add_le _ _).trans (add_le_add hS hI)

private theorem integrable_weightedPartialSum {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} {M : ℝ}
    (h : IsBoundedMartingaleDiff η ℱ μ M) (α : ℕ → ℝ) (n : ℕ) :
    Integrable (weightedPartialSum α η n) μ := by
  unfold weightedPartialSum
  exact MeasureTheory.integrable_finsetSum _ (fun k _ => (h.integrable k).const_mul (α k))

private theorem stronglyAdapted_weightedPartialSum {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} {M : ℝ}
    (h : IsBoundedMartingaleDiff η ℱ μ M) (α : ℕ → ℝ) :
    StronglyAdapted ℱ (weightedPartialSum α η) := by
  intro n
  unfold weightedPartialSum
  refine Finset.stronglyMeasurable_fun_sum _ ?_
  intro k hk
  have hkn : k + 1 ≤ n := Finset.mem_range.mp hk
  exact ((h.measurable_succ k).const_mul (α k)).mono (ℱ.mono hkn)

private theorem condExp_alpha_mul_eta_eq_zero {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} {M : ℝ}
    (h : IsBoundedMartingaleDiff η ℱ μ M) (α : ℕ → ℝ) (n : ℕ) :
    μ[fun ω => α n * η n ω | ℱ n] =ᵐ[μ] (fun _ => (0 : ℝ)) := by
  have h_smul : (fun ω => α n * η n ω) = (α n) • (η n) := by
    funext ω
    simp [smul_eq_mul]
  rw [h_smul]
  have h1 : μ[((α n) • (η n) : Ω → ℝ) | ℱ n] =ᵐ[μ] (α n) • μ[η n | ℱ n] :=
    condExp_smul (μ := μ) (m := ℱ n) (α n) (η n)
  filter_upwards [h1, h.cond_zero n] with ω hsmul hzero
  rw [hsmul]
  show (α n) • _ = (0 : ℝ)
  rw [hzero]
  simp

private theorem condExp_weightedPartialSum_succ {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} [IsFiniteMeasure μ] {M : ℝ}
    (h : IsBoundedMartingaleDiff η ℱ μ M) (α : ℕ → ℝ) (n : ℕ) :
    μ[weightedPartialSum α η (n + 1) | ℱ n] =ᵐ[μ] weightedPartialSum α η n := by
  have h_eq : weightedPartialSum α η (n + 1) =
      fun ω => weightedPartialSum α η n ω + α n * η n ω := by
    funext ω
    exact weightedPartialSum_succ α η n ω
  rw [h_eq]
  have hS_int := integrable_weightedPartialSum h α n
  have hInc_int := (h.integrable n).const_mul (α n)
  have h_add : μ[fun ω => weightedPartialSum α η n ω + α n * η n ω | ℱ n]
      =ᵐ[μ] μ[weightedPartialSum α η n | ℱ n] + μ[fun ω => α n * η n ω | ℱ n] :=
    condExp_add hS_int hInc_int (ℱ n)
  have hS_cond : μ[weightedPartialSum α η n | ℱ n] = weightedPartialSum α η n :=
    condExp_of_stronglyMeasurable (ℱ.le n) (stronglyAdapted_weightedPartialSum h α n) hS_int
  have hInc_zero := condExp_alpha_mul_eta_eq_zero h α n
  filter_upwards [h_add, hInc_zero] with ω hadd hzero
  rw [hadd, Pi.add_apply, hS_cond, hzero]
  ring

/-- `weightedPartialSum α η` is a `Martingale` with respect to filtration `ℱ` and measure `μ`. -/
theorem martingale_weightedPartialSum {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} [IsFiniteMeasure μ] {M : ℝ}
    (h : IsBoundedMartingaleDiff η ℱ μ M) (α : ℕ → ℝ) :
    Martingale (weightedPartialSum α η) ℱ μ := by
  have hAdapt := stronglyAdapted_weightedPartialSum h α
  have hInt := integrable_weightedPartialSum h α
  have hSuper : Supermartingale (weightedPartialSum α η) ℱ μ := by
    refine supermartingale_of_condExp_sub_nonneg_nat hAdapt hInt ?_
    intro i
    have hLin : μ[weightedPartialSum α η i - weightedPartialSum α η (i + 1) | ℱ i]
        =ᵐ[μ] μ[weightedPartialSum α η i | ℱ i] - μ[weightedPartialSum α η (i + 1) | ℱ i] :=
      condExp_sub (hInt i) (hInt (i + 1)) (ℱ i)
    have hSelf : μ[weightedPartialSum α η i | ℱ i] = weightedPartialSum α η i :=
      condExp_of_stronglyMeasurable (ℱ.le i) (hAdapt i) (hInt i)
    have hSucc := condExp_weightedPartialSum_succ h α i
    filter_upwards [hLin, hSucc] with ω hL hS
    rw [Pi.zero_apply, hL, Pi.sub_apply, hSelf, hS]
    linarith
  have hSub : Submartingale (weightedPartialSum α η) ℱ μ := by
    have hSuperNeg : Supermartingale (-weightedPartialSum α η) ℱ μ := by
      refine supermartingale_of_condExp_sub_nonneg_nat hAdapt.neg (fun n => (hInt n).neg) ?_
      intro i
      have hLin : μ[(-weightedPartialSum α η) i - (-weightedPartialSum α η) (i + 1) | ℱ i]
          =ᵐ[μ] μ[(-weightedPartialSum α η) i | ℱ i] - μ[(-weightedPartialSum α η) (i + 1) | ℱ i] :=
        condExp_sub (hInt i).neg (hInt (i + 1)).neg (ℱ i)
      have hSelf : μ[(-weightedPartialSum α η) i | ℱ i] = (-weightedPartialSum α η) i :=
        condExp_of_stronglyMeasurable (ℱ.le i) (hAdapt.neg i) (hInt i).neg
      have hNegSucc : μ[(-weightedPartialSum α η) (i + 1) | ℱ i]
          =ᵐ[μ] -μ[weightedPartialSum α η (i + 1) | ℱ i] :=
        condExp_neg (weightedPartialSum α η (i + 1)) (ℱ i)
      have hSucc := condExp_weightedPartialSum_succ h α i
      filter_upwards [hLin, hNegSucc, hSucc] with ω hL hNS hS
      rw [Pi.zero_apply, hL, Pi.sub_apply, hSelf, hNS]
      simp only [Pi.neg_apply]
      linarith
    simpa using hSuperNeg.neg
  exact martingale_iff.mpr ⟨hSuper, hSub⟩

private theorem integrable_weightedPartialSum_sq {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} [IsFiniteMeasure μ] {M : ℝ}
    (h : IsBoundedMartingaleDiff η ℱ μ M) (α : ℕ → ℝ) (n : ℕ) :
    Integrable (fun ω => (weightedPartialSum α η n ω) ^ 2) μ := by
  let B : ℝ := (∑ k ∈ Finset.range n, |α k|) * M
  have hS_meas : StronglyMeasurable (weightedPartialSum α η n) :=
    (stronglyAdapted_weightedPartialSum h α n).mono (ℱ.le n)
  refine Integrable.of_bound ((hS_meas.pow 2).aestronglyMeasurable) (B ^ 2) ?_
  filter_upwards [abs_weightedPartialSum_le h α n] with ω hS
  rw [Real.norm_eq_abs, abs_of_nonneg (sq_nonneg _), ← sq_abs]
  exact pow_le_pow_left₀ (abs_nonneg _) hS 2

private theorem integrable_weightedPartialSum_mul_increment {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} [IsFiniteMeasure μ] {M : ℝ}
    (h : IsBoundedMartingaleDiff η ℱ μ M) (α : ℕ → ℝ) (n : ℕ) :
    Integrable (fun ω => (α n * weightedPartialSum α η n ω) * η n ω) μ := by
  let B : ℝ := (∑ k ∈ Finset.range n, |α k|) * M
  have hB_nn : 0 ≤ B :=
    mul_nonneg (Finset.sum_nonneg (fun _ _ => abs_nonneg _)) h.M_nonneg
  have hS_meas : StronglyMeasurable (weightedPartialSum α η n) :=
    (stronglyAdapted_weightedPartialSum h α n).mono (ℱ.le n)
  have hProd_meas : StronglyMeasurable (fun ω => (α n * weightedPartialSum α η n ω) * η n ω) :=
    (hS_meas.const_mul (α n)).mul ((h.measurable_succ n).mono (ℱ.le (n + 1)))
  refine Integrable.of_bound hProd_meas.aestronglyMeasurable ((|α n| * B) * M) ?_
  filter_upwards [abs_weightedPartialSum_le h α n, h.bounded n] with ω hS hη_bdd
  rw [Real.norm_eq_abs, abs_mul, abs_mul]
  have h1 : |α n| * |weightedPartialSum α η n ω| ≤ |α n| * B :=
    mul_le_mul_of_nonneg_left hS (abs_nonneg _)
  exact mul_le_mul h1 hη_bdd (abs_nonneg _) (mul_nonneg (abs_nonneg _) hB_nn)

private theorem integrable_sq_alpha_mul_eta {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} [IsFiniteMeasure μ] {M : ℝ}
    (h : IsBoundedMartingaleDiff η ℱ μ M) (α : ℕ → ℝ) (n : ℕ) :
    Integrable (fun ω => (α n * η n ω) ^ 2) μ := by
  have h_meas : StronglyMeasurable (fun ω => (α n * η n ω) ^ 2) :=
    (((h.measurable_succ n).mono (ℱ.le (n + 1))).const_mul (α n)).pow 2
  refine Integrable.of_bound h_meas.aestronglyMeasurable ((α n) ^ 2 * M ^ 2) ?_
  filter_upwards [sq_alpha_mul_eta_le h α n] with ω hsq
  rw [Real.norm_eq_abs, abs_of_nonneg (sq_nonneg _)]
  exact hsq

/-- $L^2$ orthogonality variance bound on a probability space:
    `∫ (weightedPartialSum α η n ω)^2 ∂μ ≤ M^2 * ∑_{k < n} (α k)^2`. -/
theorem weightedPartialSum_sq_integral_le {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} [IsProbabilityMeasure μ] {M : ℝ}
    (hη : IsBoundedMartingaleDiff η ℱ μ M) (α : ℕ → ℝ) (n : ℕ) :
    ∫ ω, (weightedPartialSum α η n ω) ^ 2 ∂μ ≤
      M ^ 2 * ∑ k ∈ Finset.range n, (α k) ^ 2 := by
  induction n with
  | zero =>
    simp [weightedPartialSum_zero]
  | succ k ih =>
    have h_expand : (fun ω => (weightedPartialSum α η (k + 1) ω) ^ 2) =
        fun ω => ((weightedPartialSum α η k ω) ^ 2 +
          2 * ((α k * weightedPartialSum α η k ω) * η k ω)) + (α k * η k ω) ^ 2 := by
      funext ω
      rw [weightedPartialSum_succ]
      ring
    have hS2_int := integrable_weightedPartialSum_sq hη α k
    have hCross_int := integrable_weightedPartialSum_mul_increment hη α k
    have h2Cross_int : Integrable
        (fun ω => 2 * ((α k * weightedPartialSum α η k ω) * η k ω)) μ :=
      hCross_int.const_mul 2
    have h12_int : Integrable
        (fun ω => (weightedPartialSum α η k ω) ^ 2 +
          2 * ((α k * weightedPartialSum α η k ω) * η k ω)) μ :=
      hS2_int.add h2Cross_int
    have hInc2_int := integrable_sq_alpha_mul_eta hη α k
    have hCross_zero : ∫ ω, (α k * weightedPartialSum α η k ω) * η k ω ∂μ = 0 := by
      have hS_meas : StronglyMeasurable[ℱ k] (fun ω => α k * weightedPartialSum α η k ω) :=
        (stronglyAdapted_weightedPartialSum hη α k).const_mul (α k)
      have h_pull : μ[(fun ω => α k * weightedPartialSum α η k ω) * η k | ℱ k]
          =ᵐ[μ] (fun ω => α k * weightedPartialSum α η k ω) * μ[η k | ℱ k] :=
        condExp_mul_of_stronglyMeasurable_left (μ := μ) (m := ℱ k)
          hS_meas hCross_int (hη.integrable k)
      have hCond : μ[fun ω => (α k * weightedPartialSum α η k ω) * η k ω | ℱ k]
          =ᵐ[μ] (fun _ => (0 : ℝ)) := by
        filter_upwards [h_pull, hη.cond_zero k] with ω hpull hzero
        have hpull' : μ[fun ω' => (α k * weightedPartialSum α η k ω') * η k ω' | ℱ k] ω =
            (α k * weightedPartialSum α η k ω) * μ[η k | ℱ k] ω := hpull
        have hzero' : μ[η k | ℱ k] ω = 0 := hzero
        rw [hpull', hzero', mul_zero]
      have hIntEq : ∫ ω, μ[fun ω' => (α k * weightedPartialSum α η k ω') * η k ω' | ℱ k] ω ∂μ
          = ∫ ω, (α k * weightedPartialSum α η k ω) * η k ω ∂μ :=
        integral_condExp (ℱ.le k)
      have hZero : ∫ ω, μ[fun ω' => (α k * weightedPartialSum α η k ω') * η k ω' | ℱ k] ω ∂μ = 0 := by
        rw [integral_congr_ae hCond]
        simp
      linarith
    rw [h_expand, integral_add h12_int hInc2_int,
      integral_add hS2_int h2Cross_int, integral_const_mul, hCross_zero]
    have hInc2_le : ∫ ω, (α k * η k ω) ^ 2 ∂μ ≤ (α k) ^ 2 * M ^ 2 := by
      calc ∫ ω, (α k * η k ω) ^ 2 ∂μ
          ≤ ∫ _, (α k) ^ 2 * M ^ 2 ∂μ :=
            integral_mono_ae hInc2_int (integrable_const _) (sq_alpha_mul_eta_le hη α k)
        _ = (α k) ^ 2 * M ^ 2 := by simp
    rw [Finset.sum_range_succ, mul_add]
    linarith

/-- Uniform $L^1$ (`eLpNorm · 1 μ`) bound from square-summable weights via `|x| ≤ (x^2 + 1) / 2`. -/
theorem weightedPartialSum_eLpNorm_one_le {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} [IsProbabilityMeasure μ] {M : ℝ}
    (hη : IsBoundedMartingaleDiff η ℱ μ M)
    {α : ℕ → ℝ} (hα_sq : Summable (fun n => (α n) ^ 2)) (n : ℕ) :
    eLpNorm (weightedPartialSum α η n) 1 μ ≤
      (Real.toNNReal ((M ^ 2 * (∑' k, (α k) ^ 2) + 1) / 2) : ℝ≥0∞) := by
  have hS_int : Integrable (weightedPartialSum α η n) μ :=
    integrable_weightedPartialSum hη α n
  rw [eLpNorm_one_eq_lintegral_eNorm hS_int.aestronglyMeasurable,
    ← ofReal_integral_norm_eq_lintegral_eNorm hS_int]
  have h_pt : ∀ ω, ‖weightedPartialSum α η n ω‖ ≤
      ((weightedPartialSum α η n ω) ^ 2 + 1) / 2 := by
    intro ω
    rw [Real.norm_eq_abs]
    have hsq : |weightedPartialSum α η n ω| ^ 2 = (weightedPartialSum α η n ω) ^ 2 :=
      sq_abs _
    nlinarith [sq_nonneg (|weightedPartialSum α η n ω| - 1)]
  have hS2_int := integrable_weightedPartialSum_sq hη α n
  have hR_int : Integrable (fun ω => ((weightedPartialSum α η n ω) ^ 2 + 1) / 2) μ :=
    (hS2_int.add (integrable_const (1 : ℝ))).div_const 2
  have h_int_le : ∫ ω, ‖weightedPartialSum α η n ω‖ ∂μ ≤
      ((∫ ω, (weightedPartialSum α η n ω) ^ 2 ∂μ) + 1) / 2 := by
    calc ∫ ω, ‖weightedPartialSum α η n ω‖ ∂μ
        ≤ ∫ ω, ((weightedPartialSum α η n ω) ^ 2 + 1) / 2 ∂μ :=
          integral_mono hS_int.norm hR_int h_pt
      _ = ((∫ ω, (weightedPartialSum α η n ω) ^ 2 ∂μ) + 1) / 2 := by
          rw [integral_div, integral_add hS2_int (integrable_const (1 : ℝ))]
          simp
  have h_sum_le : ∑ k ∈ Finset.range n, (α k) ^ 2 ≤ ∑' k, (α k) ^ 2 :=
    Summable.sum_le_tsum (Finset.range n) (fun k _ => sq_nonneg (α k)) hα_sq
  have h_sq_le : ∫ ω, (weightedPartialSum α η n ω) ^ 2 ∂μ ≤ M ^ 2 * ∑' k, (α k) ^ 2 :=
    (weightedPartialSum_sq_integral_le hη α n).trans
      (mul_le_mul_of_nonneg_left h_sum_le (sq_nonneg M))
  have h_bound : ∫ ω, ‖weightedPartialSum α η n ω‖ ∂μ ≤
      (M ^ 2 * (∑' k, (α k) ^ 2) + 1) / 2 := by
    linarith
  exact ENNReal.ofReal_le_ofReal h_bound

/-- **Martingale $L^2 \to L^1 \to$ Doob almost-sure convergence bridge**:
    given a bounded martingale-difference sequence `η` (`IsBoundedMartingaleDiff η ℱ μ M`) on a
    probability space and square-summable deterministic weights `∑ (α n)^2 < ∞`, the weighted
    partial sum `weightedPartialSum α η n ω` converges almost surely as `n → ∞`. -/
theorem martingale_l2_ae_tendsto {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} [IsProbabilityMeasure μ] {M : ℝ}
    (hη : IsBoundedMartingaleDiff η ℱ μ M)
    {α : ℕ → ℝ} (hα_sq : Summable (fun n => (α n) ^ 2)) :
    ∀ᵐ ω ∂μ, ∃ c : ℝ,
      Filter.Tendsto (fun n => weightedPartialSum α η n ω) Filter.atTop (nhds c) :=
  (martingale_weightedPartialSum hη α).submartingale.exists_ae_tendsto_of_bdd
    ((iSup_le (weightedPartialSum_eLpNorm_one_le hη hα_sq)).trans_lt ENNReal.coe_lt_top)

/-- Alias for `martingale_l2_ae_tendsto`. -/
theorem weightedPartialSum_ae_tendsto_of_summable_sq {Ω : Type*} {m : MeasurableSpace Ω}
    {η : ℕ → Ω → ℝ} {ℱ : Filtration ℕ m} {μ : Measure Ω} [IsProbabilityMeasure μ] {M : ℝ}
    (hη : IsBoundedMartingaleDiff η ℱ μ M)
    {α : ℕ → ℝ} (hα_sq : Summable (fun n => (α n) ^ 2)) :
    ∀ᵐ ω ∂μ, ∃ c : ℝ,
      Filter.Tendsto (fun n => weightedPartialSum α η n ω) Filter.atTop (nhds c) :=
  martingale_l2_ae_tendsto hη hα_sq

end AltProof.Stochastic
