set_option autoImplicit false

namespace RequiredTrace

inductive Access where
  | open | closed
  deriving DecidableEq

inductive Input where
  | read | withdraw

inductive Event where
  | served | withdrawn | denied
  deriving DecidableEq

def step (canWithdraw : Bool) (state : Access) (input : Input) :
    Option (Event × Access) :=
  match state, input with
  | .open, .read => some (.served, .open)
  | .closed, .read => some (.denied, .closed)
  | .open, .withdraw => if canWithdraw then some (.withdrawn, .closed) else none
  | .closed, .withdraw => none

def replay (canWithdraw : Bool) (state : Access) :
    List Input → Option (List Event × Access)
  | [] => some ([], state)
  | input :: rest => do
      let (event, next) ← step canWithdraw state input
      let (events, finalState) ← replay canWithdraw next rest
      some (event :: events, finalState)

def initial : Access := .open

def stepMatch (source target : Bool) : Prop :=
  ∀ a b : Access, a = b → ∀ (input : Input) (event : Event) (a' : Access),
    step source a input = some (event, a') →
      ∃ b', step target b input = some (event, b') ∧ a' = b'

/-- Equality relates the initial states and matches every step in both directions. -/
theorem omittedWithdrawalBisimulates : initial = initial ∧
    stepMatch false false ∧ stepMatch false false := by
  have witness : stepMatch false false := by
    intro a b related input event next observed
    subst b
    exact ⟨next, observed, rfl⟩
  exact ⟨rfl, witness, witness⟩

-- A read supplies a reachable transition even with withdrawal missing.
example : replay false initial [.read] = some ([.served], .open) := by decide

-- The independently required scenario starts open and observes withdrawal followed by denial.
def requiredInputs : List Input := [.withdraw, .read]

example : replay false initial requiredInputs ≠ some ([.withdrawn, .denied], .closed) := by
  decide

example : replay true initial requiredInputs = some ([.withdrawn, .denied], .closed) := by
  decide

end RequiredTrace
