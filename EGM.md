# proof-skills Blueprint

## System Overview

`proof-skills` is the distribution hub for 46 Lean 4 and Mathlib4 proof skills, templates, Zettelkasten knowledge graph (`zettelkasten/`, `kuzu/prover_knowledge.kz`), and zero-dependency verification gates packaged for APM (`apm.yml`), Claude Code (`plugin.json`), and Gemini CLI (`gemini-extension.json`).

Core governance, documentation, and entry points:
- [README.md](./README.md) & [USER_GUIDE.md](./USER_GUIDE.md): Repository overview, skill catalog, and installation/usage guide.
- [AGENTS.md](./AGENTS.md), [ARCHITECTURE.md](./ARCHITECTURE.md), [GUARDRAILS.md](./GUARDRAILS.md), [FACETS.md](./FACETS.md), [ROLES.md](./ROLES.md), & [TAXONOMY.md](./TAXONOMY.md): Agent contracts, skill taxonomy, and safety guardrails.
- [apm.yml](./apm.yml), [plugin.json](./plugin.json), & [gemini-extension.json](./gemini-extension.json): Cross-harness package manifests.
- [.github/workflows/skill-lint.yml](./.github/workflows/skill-lint.yml) & [.github/workflows/eval-smoke.yml](./.github/workflows/eval-smoke.yml): CI verification gates.

## Subdirectories & System Boundaries

- `skills/`: 46 Lean 4 / Mathlib4 `SKILL.md` definitions (`hot` and `warm` tiers) with validated predecessor/successor DAG links.
- `packages/altproof/`: AltProof Lean 4 package and exemplars.
- `templates/`: Core and domain Lean 4 templates and exemplars (`templates/core/examples`).
- `tools/`: Embedded `tools/lean-lsp-mcp` submodule (WASM `lean-rules` engine), `tools/lean-serve-broker/`, and `tools/visualizer/`.
- `scripts/`: Structural, APM, rule-citation, privacy, conformance, handbook-table, Zettelkasten, and evaluation gates (`scripts/check-structure`, `scripts/lint/`, `scripts/skill-audit/`, `scripts/lean/`, `scripts/eval/`).
- `zettelkasten/` & `graph/` & `kuzu/`: Zettelkasten notes and deterministic Kuzu public knowledge archive (`kuzu/prover_knowledge.kz`).
- `tests/`: Pytest suite including Core Lean `v4.34.1` compilation (`PROOF_SKILLS_REQUIRE_LEAN=1`).

## Global Invariants

- **Skill & APM Integrity**: All 46 skills must pass `scripts/check-structure --strict`, `scripts/lint/apm_validate.py --strict`, `scripts/lint/rule_citations.py --strict`, and `scripts/skill-audit/check_conformance.py --fail-on any` with zero broken `@skill` or relative Markdown links.
- **Engine & Knowledge Sync**: `tools/lean-lsp-mcp` submodule pin must pass `scripts/check-engine-pin`; `vendor/itp-ontology/handbook-tables.v1.json` must match `scripts/lean/compile_handbook_tables.py --check`; `zettelkasten/` must pass `zettelkasten_lint.py --strict`; and `kuzu/prover_knowledge.kz` must match `graph/export_kuzu.py --check-public`.
- **Privacy & Confidentiality**: `scripts/lint/privacy_audit.py` must report 0 violations across all text, archive, and binary files.
- **Core Lean Profile**: `packages/altproof` and `templates/core/examples` must pass `node tools/lean-lsp-mcp/bin/lean-rules.js --profile=core`.

## Global Side Effects

- `scripts/lean/compile_handbook_tables.py` (without `--check`) regenerates `vendor/itp-ontology/handbook-tables.v1.json`.
- `pytest` with `PROOF_SKILLS_REQUIRE_LEAN=1` invokes `lean` / `lake` to compile Lean `v4.34.1` verification fixtures.

## System Verification

- Structure, APM, citations, conformance, privacy: `python3 scripts/check-structure --strict && python3 scripts/lint/apm_validate.py --strict && python3 scripts/lint/rule_citations.py --strict && python3 scripts/skill-audit/check_conformance.py --fail-on any && python3 scripts/lint/privacy_audit.py`
- Handbook, Zettelkasten, Kuzu, Eval: `python3 scripts/lean/compile_handbook_tables.py --check && python3 scripts/lean/zettelkasten_lint.py --zk-dir zettelkasten --strict && python3 graph/export_kuzu.py --check-public kuzu/prover_knowledge.kz && python3 scripts/eval/run_eval.py`
- Proof quality, broker, visualizer, and full pytest: `python3 scripts/lean/proof_quality_test.py && python3 tools/lean-serve-broker/test_lean_serve_broker.py && node tools/visualizer/test_lean_dag_visualizer.mjs && PROOF_SKILLS_REQUIRE_LEAN=1 pytest -q`
