/-
  Core-only Lean 4 CPS branch combinators (zero Mathlib dependency).
-/

namespace LeanKernelKit.CPS

/-- Defunctionalized CPS conditional that avoids duplicating continuation terms in kernel WHNF. -/
@[inline] def cpsCond {α β : Type} (c : Bool) (t f : α) (k : α → β) : β :=
  k (if c then t else f)

theorem cpsCond_eq {α β : Type} (c : Bool) (t f : α) (k : α → β) :
    cpsCond c t f k = if c then k t else k f := by
  cases c <;> rfl

/-- Join-point specialization for two-step boolean dispatch. -/
@[inline] def cpsCond2 {α β : Type} (c1 c2 : Bool) (a b c d : α) (k : α → β) : β :=
  k (if c1 then (if c2 then a else b) else (if c2 then c else d))

theorem cpsCond2_eq {α β : Type} (c1 c2 : Bool) (a b c d : α) (k : α → β) :
    cpsCond2 c1 c2 a b c d k =
      if c1 then (if c2 then k a else k b) else (if c2 then k c else k d) := by
  cases c1 <;> cases c2 <;> rfl

end LeanKernelKit.CPS
