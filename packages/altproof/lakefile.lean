import Lake
open Lake DSL

package altproof where
  version := v!"0.6.1"
  leanOptions := #[
    ⟨`autoImplicit, false⟩
  ]

require mathlib from git
  "https://github.com/leanprover-community/mathlib4.git" @ "v4.36.0"

lean_lib AltProofClosers where
  srcDir := "."
  roots := #[`AltProof.Closers]

lean_lib AltProofStochastic where
  srcDir := "."
  roots := #[`AltProof.Stochastic]

@[default_target]
lean_lib AltProof where
  srcDir := "."
  roots := #[`AltProof]
