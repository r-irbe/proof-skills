---
type: review
id: REV-2026-12-10-interactive-tooling
date: 2026-12-10
status: approved
prs:
  - r-irbe/lean4-lsp-mcp#20
  - r-irbe/proof-skills#10
---

# Review: interactive Lean tooling release

## Scope

Review the `lean4-lsp-mcp` 0.9.0 release and the `proof-skills` pin update.
The release adds completion support, file outlines, resolved code actions,
widget introspection, and optional Hammer premise retrieval.

## Review checklist

- [x] Engine implementation and tool-schema review.
- [x] Role allowlist and capability metadata review.
- [x] Source/path confinement and bounded-output review.
- [x] Local full-suite execution on the release branch.
- [x] Exact `proof-skills` PR-head execution.
- [x] Privacy, structure, conformance, APM, and engine-pin checks.

## Evidence

Engine release branch:

- `npm test`: full suite passed with an isolated `TMPDIR`.
- `lean_code_actions`: a real `simp?` file returned
  `simp only [add_zero]` with a resolved 1-based text edit.
- `lean_get_widgets` / `lean_get_widget_source`: a real ProofWidgets demo
  returned `ProofWidgets.HtmlDisplayPanel` and 1256 bytes of JavaScript.
- `lean_hammer_premise`: a local HTTP server received the first goal and
  returned premise names.

`proof-skills` PR head `024448d`:

- `python3 -m pytest -q`: 304 passed, 11 subtests passed.
- `python3 scripts/check-engine-pin`: PASS.
- `python3 scripts/check-structure --strict`: PASS, 43 skills, 0 warnings.
- `python3 scripts/skill-audit/check_conformance.py --fail-on any`: PASS.
- `python3 scripts/lint/apm_validate.py --strict`: PASS.
- `python3 scripts/lint/privacy_audit.py --json`: PASS, 0 violations.

The engine pin in the PR head is the merged engine commit
`a9ef80943ee5b12a6edfe75903d45ea88d78785c`.

## CI status

GitHub Actions jobs on both PRs and on `main` fail before any step with an
empty runner name. The same pattern appears on unrelated `main` commits,
so this is an infrastructure/runner assignment failure, not a test failure.
The local runs above are the substantive verification.

## Verdict

Approve `proof-skills` PR #10 for merge. Engine PR #20 is already merged.
Do not use an admin/protected-branch bypass; merge through the normal PR
workflow.
