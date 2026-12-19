# packages Peanut

Lean 4 workspace packages providing AltProof tactic routing/closers and LeanKernelKit kernel-level primitives.

## Interface

- [altproof/AltProof/Core.lean](./altproof/AltProof/Core.lean): `Route`, `routeTable`, `CostWeights`, and `computeCostX10` for route cost ranking.
- [altproof/AltProof/GoalFeatures.lean](./altproof/AltProof/GoalFeatures.lean): `GoalFeatures` and `GoalFeatures.merge` for goal feature extraction.
- [altproof/AltProof/Closers.lean](./altproof/AltProof/Closers.lean): Reusable closing lemmas (`sup'_const_mul_of_nonneg`, `fin_card_filter_Ico`, `natAbs_le_div_of_cast_abs_le`, `zero_sum_vecMul_l1_le_of_entry_floor`).
- [altproof/AltProof/Stochastic.lean](./altproof/AltProof/Stochastic.lean): Martingale difference bounds (`IsBoundedMartingaleDiff`, `weightedPartialSum`, `martingale_weightedPartialSum`, `weightedPartialSum_sq_integral_le`).
- [altproof/AltProof/Tactics.lean](./altproof/AltProof/Tactics.lean) & [altproof/AltProof/Tests.lean](./altproof/AltProof/Tests.lean): `CandidateResult` and regression pins (`cost_extraction_outranks_pin`, `two_axis_eval_pareto_pins`).
- [lean-kernel-kit/LeanKernelKit/BitwiseSWAR.lean](./lean-kernel-kit/LeanKernelKit/BitwiseSWAR.lean): `pack2_lt_bound` SWAR packing lemma.
- [lean-kernel-kit/LeanKernelKit/CPSBranch.lean](./lean-kernel-kit/LeanKernelKit/CPSBranch.lean): `cpsCond_eq` and `cpsCond2_eq` CPS branching lemmas.
- [lean-kernel-kit/LeanKernelKit/DynamicSieve.lean](./lean-kernel-kit/LeanKernelKit/DynamicSieve.lean): `coprime30_period`, `coprime30_one`, `coprime30_two` wheel-30 sieve lemmas.

## Invariants

- Both `packages/altproof` and `packages/lean-kernel-kit` pin their Lean toolchain via `lean-toolchain` and `lake-manifest.json`.
- `packages/altproof` must pass `node tools/lean-lsp-mcp/bin/lean-rules.js --profile=core`.
- No `sorry` or unapproved axioms in exported theorems.

## Side Effects

- Running `lake build` inside `packages/altproof` or `packages/lean-kernel-kit` writes `.lake/` build artifacts and `.olean` files.

## Verification

- `node tools/lean-lsp-mcp/bin/lean-rules.js --profile=core packages/altproof`
- `PROOF_SKILLS_REQUIRE_LEAN=1 pytest -q tests/lean/`
