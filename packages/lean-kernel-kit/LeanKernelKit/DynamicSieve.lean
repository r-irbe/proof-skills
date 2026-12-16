/-
  Core-only Lean 4 mod-30 wheel sieve predicate (zero Mathlib dependency).
-/

namespace LeanKernelKit.Sieve

/-- Returns `true` iff `n` is coprime to 2, 3, and 5 (mod-30 wheel candidate). -/
@[inline] def coprime30 (n : Nat) : Bool :=
  let r := n % 30
  r == 1 || r == 7 || r == 11 || r == 13 || r == 17 || r == 19 || r == 23 || r == 29

theorem coprime30_period (n : Nat) : coprime30 (n + 30) = coprime30 n := by
  unfold coprime30
  simp

theorem coprime30_one : coprime30 1 = true := by decide

theorem coprime30_two : coprime30 2 = false := by decide

end LeanKernelKit.Sieve
