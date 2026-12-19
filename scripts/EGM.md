# scripts Peanut

Verification gates, Lean 4 analysis/repair tools, Elo/Glicko-2 ranking, and evaluation runners.

## Interface

- [check-structure](./check-structure), [check-engine-pin](./check-engine-pin), [check_conformance.py](./check_conformance.py): Top-level structure, submodule pin, and skill-conformance gates.
- [lint/apm_validate.py](./lint/apm_validate.py): `validate`, `load_yaml_frontmatter` for `apm.yml` and skill frontmatter validation.
- [lint/privacy_audit.py](./lint/privacy_audit.py): `_scan_text`, `_scan_binary_bytes` for secret and PII scanning across text and archives.
- [lint/rule_citations.py](./lint/rule_citations.py): `load_catalog`, `find_citations`, `check` for verifying rule citation references.
- [skill-audit/check_conformance.py](./skill-audit/check_conformance.py): `parse_frontmatter`, `load_skills`, `audit_v2`, `audit_dag` for skill v2 and DAG conformance.
- [eval/run_eval.py](./eval/run_eval.py), [eval/baseline.py](./eval/baseline.py), [eval/calibrate_judge.py](./eval/calibrate_judge.py), [eval/multi_model.py](./eval/multi_model.py): Eval harness (`load_case`, `CaseRun`, `Diff`, `parse_transcript`, `PlayerResult`).
- [elo/elo.py](./elo/elo.py), [elo/glicko2.py](./elo/glicko2.py), [elo/per_rubric_elo.py](./elo/per_rubric_elo.py), [elo/check_regression.py](./elo/check_regression.py): Rating computation (`compute_elo`, `Rating`, `PlayerState`) and regression checks.
- [lean/axiom_audit.py](./lean/axiom_audit.py), [lean/apollo_repair.py](./lean/apollo_repair.py), [lean/blueprint_dag_scheduler.py](./lean/blueprint_dag_scheduler.py), [lean/zettelkasten_lint.py](./lean/zettelkasten_lint.py): Lean axiom auditing, solver cascade repair (`ProofTree`), blueprint DAG scheduling (`parse_blueprint_dag`), and Zettelkasten linting.

## Invariants

- All 46 skills must pass `check-structure --strict`, `lint/apm_validate.py --strict`, `lint/rule_citations.py --strict`, and `skill-audit/check_conformance.py --fail-on any`.
- `lint/privacy_audit.py` must report 0 violations across all tracked files.
- `lean/compile_handbook_tables.py --check` and `lean/zettelkasten_lint.py --zk-dir zettelkasten --strict` must succeed without drift.

## Side Effects

- `lean/compile_handbook_tables.py` (without `--check`) overwrites `vendor/itp-ontology/handbook-tables.v1.json`.
- `elo/render_leaderboard_html.py` and `eval/baseline.py` write output reports or baseline files when invoked in write mode.

## Verification

- `python3 scripts/check-structure --strict && python3 scripts/lint/apm_validate.py --strict && python3 scripts/lint/rule_citations.py --strict`
- `python3 scripts/skill-audit/check_conformance.py --fail-on any && python3 scripts/lint/privacy_audit.py`
- `python3 scripts/eval/run_eval.py && python3 scripts/lean/proof_quality_test.py`
