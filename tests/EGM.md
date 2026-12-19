# tests Peanut

Pytest verification suite covering AltProof heuristics, Lean 4 compilation, privacy, conformance, and graph/kernel tooling.

## Interface

- [altproof/test_apply_pilot.py](./altproof/test_apply_pilot.py): `test_green_applies_edits`, `test_red_reverts_all_files`, `test_missing_anchor_fails_before_any_write`.
- [altproof/test_autoslim_safety.py](./altproof/test_autoslim_safety.py): `test_wrapper_preserves_symlink_paths_for_strict_engine_validation`, `test_zero_candidate_receipt_does_not_claim_kernel_verification`.
- [altproof/test_council_stv.py](./altproof/test_council_stv.py): `test_first_round_majority`, `test_elimination_flip_via_transfer`, `test_tiebreak_is_deterministic`.
- [lean/test_altproof_calibration.py](./lean/test_altproof_calibration.py), [lean/test_axiom_audit_exclusions.py](./lean/test_axiom_audit_exclusions.py), [lean/test_export_cone_gate.py](./lean/test_export_cone_gate.py): Lean-gated calibration, axiom-audit, and export-cone tests.
- [test_check_conformance.py](./test_check_conformance.py), [test_check_engine_pin.py](./test_check_engine_pin.py), [test_privacy_audit.py](./test_privacy_audit.py), [test_rule_citations.py](./test_rule_citations.py): Gate regression tests.
- [test_graph_query_ontology.py](./test_graph_query_ontology.py), [test_kernel_census.py](./test_kernel_census.py), [test_twinlit_pmu.py](./test_twinlit_pmu.py): Knowledge-graph, kernel-census, and PMU tests.

## Invariants

- All non-Lean tests pass without `PROOF_SKILLS_REQUIRE_LEAN=1`.
- Lean compilation tests enforce Lean `v4.34.1` compatibility when `PROOF_SKILLS_REQUIRE_LEAN=1` is set.
- Pilot edit tests (`test_apply_pilot.py`) guarantee atomic rollback on red builds or missing anchors.

## Side Effects

- Tests create temporary directories/fixtures under pytest `tmp_path`.
- When `PROOF_SKILLS_REQUIRE_LEAN=1`, Lean tests invoke `lean` / `lake` subprocesses.

## Verification

- `pytest -q`
- `PROOF_SKILLS_REQUIRE_LEAN=1 pytest -q`
