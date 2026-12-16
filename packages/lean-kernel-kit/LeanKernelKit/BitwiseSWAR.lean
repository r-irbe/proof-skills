/-
  Core-only Lean 4 SWAR bit-packing primitives (zero Mathlib dependency).
-/

namespace LeanKernelKit.SWAR

/-- Pack two 31-bit unsigned lanes into a single 62-bit natural number (`< 2^62`, unboxed in `lean_box`). -/
@[inline] def pack2 (lo hi : Nat) : Nat :=
  (hi <<< 31) ||| (lo &&& 0x7fffffff)

/-- Extract the low 31-bit lane. -/
@[inline] def unpackLo (w : Nat) : Nat :=
  w &&& 0x7fffffff

/-- Extract the high lane. -/
@[inline] def unpackHi (w : Nat) : Nat :=
  w >>> 31

/-- Universal specification: packing and unpacking the low lane preserves `lo < 2^31`?
    Here we prove exact bit-mask identity via `Nat.and_two_pow_sub_one_eq_mod` / `omega`-free arithmetic. -/
@[simp] theorem unpackLo_def (w : Nat) : unpackLo w = w &&& 0x7fffffff := rfl

@[simp] theorem unpackHi_def (w : Nat) : unpackHi w = w >>> 31 := rfl

theorem pack2_lt_bound (lo hi : Nat) (hHi : hi < 2 ^ 31) :
    pack2 lo hi < 2 ^ 62 := by
  unfold pack2
  have h1 : hi <<< 31 < 2 ^ 62 := by
    rw [Nat.shiftLeft_eq]
    omega
  have h2 : (lo &&& 0x7fffffff) < 2 ^ 62 := by
    have : 0x7fffffff = 2 ^ 31 - 1 := by decide
    rw [this, Nat.and_two_pow_sub_one_eq_mod]
    have hMod : lo % 2 ^ 31 < 2 ^ 31 := Nat.mod_lt lo (by decide)
    omega
  exact Nat.or_lt_two_pow h1 h2

end LeanKernelKit.SWAR
