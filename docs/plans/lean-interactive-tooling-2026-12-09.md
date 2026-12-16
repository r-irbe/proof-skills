---
type: plan
status: implemented
date: 2026-12-09
topic: Interactive Lean tooling and release
---

# Interactive Lean tooling and release

## Goal

Deliver the next additive tooling tranche to `lean4-lsp-mcp` and distribute
it through the `proof-skills` engine pin, then prepare a release for review.

## References

- Upstream `oOo0oOo/lean-lsp-mcp` tool documentation for code actions,
  widgets, and Hammer premise search.
- Existing `lean_navigate` admitted-context machinery and `lean_goal`.
- `lean4-lsp-mcp` role-scoped `lean_skill_dispatch` allowlists.

## Scope

- Add `lean_code_actions`: resolved quick-fix and "Try This" text edits,
  with no automatic application.
- Add `lean_get_widgets` and `lean_get_widget_source`: Lean RPC widget
  introspection with string-encoded `UInt64` session and hash values.
- Add `lean_hammer_premise`: goal-to-premise retrieval through
  `LEAN_HAMMER_URL`, marked as a network capability.
- Expose all four tools through every role allowlist.
- Bump the engine version to `0.9.0`.
- Advance the `proof-skills` engine pin and run its distribution gates.
- Prepare pull requests for the feature branches; do not push default
  branches directly.

## Acceptance evidence

- `npm test` in `lean4-lsp-mcp` passes with an isolated `TMPDIR`.
- A real `simp?` file returns a resolved `simp only [...]` edit.
- A real ProofWidgets demo returns a widget and its JavaScript source.
- A local HTTP server verifies the Hammer request body and response.
- `scripts/check-engine-pin`, `scripts/check-structure`, skill
  conformance, privacy audit, and focused pytest checks pass.
- Focused proof-skills pytest runs from a path outside `.worktrees`
  because the integrity test excludes that path component.

## Distribution

- Review record: `reviews/REV-2026-12-10-interactive-tooling.md`.
- Local verification on the exact PR head: 304 pytest cases and 11
  subtests passed; strict manifest, structure, conformance, privacy,
  and engine-pin checks passed.
- Merge through the normal PR workflow; do not use an admin bypass.

- Engine version: `0.9.0`
- Engine commit: `7c191e8c16fa57814432314bc598f958ef0dc0fd`
- `proof-skills` branch: `work/interactive-tooling-20261209`
- Active integration line: `feat/wavef3-goedel-kimina-hammer` (non-default).
- Default `main` branches remain untouched; release review happens through
  pull requests.
