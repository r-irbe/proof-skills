/-
Copyright (c) 2026 Proof-Skills. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Proof-Skills Contributors
SPDX-License-Identifier: Apache-2.0
-/

module

@[expose] public section

set_option autoImplicit false

namespace AltProof.Core

/-- Structural AST features extracted from the active goal `Expr` and local context. -/
structure GoalFeatures where
  hasFinsetSum : Bool := false
  hasAbs : Bool := false
  hasIteOrDecide : Bool := false
  hasNegOrContra : Bool := false
  hasNatArith : Bool := false
  hasWellFounded : Bool := false
  hasBitVec : Bool := false
  hasEquality : Bool := false
deriving Inhabited, Repr, DecidableEq

/-- Combine two `GoalFeatures` records by logical OR. -/
def GoalFeatures.merge (a b : GoalFeatures) : GoalFeatures :=
  { hasFinsetSum := a.hasFinsetSum || b.hasFinsetSum
    hasAbs := a.hasAbs || b.hasAbs
    hasIteOrDecide := a.hasIteOrDecide || b.hasIteOrDecide
    hasNegOrContra := a.hasNegOrContra || b.hasNegOrContra
    hasNatArith := a.hasNatArith || b.hasNatArith
    hasWellFounded := a.hasWellFounded || b.hasWellFounded
    hasBitVec := a.hasBitVec || b.hasBitVec
    hasEquality := a.hasEquality || b.hasEquality }

end AltProof.Core
