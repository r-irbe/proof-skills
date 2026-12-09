---
type: plan
status: implemented
date: 2026-12-09
topic: Lean file outline tooling
---

# Lean file outline tooling

## Goal

Add a read-only `lean_file_outline` tool to `lean4-lsp-mcp` and distribute it
through the proof-skills engine pin, so an agent can inspect imports and
 declaration signatures without reading an entire Lean file.

## References

- Upstream `oOo0oOo/lean-lsp-mcp` tool description for `lean_file_outline`.
- Existing `lean_navigate` admitted-context and bounded-result machinery.
- `lean4-lsp-mcp` role-scoped `lean_skill_dispatch` allowlists.

## Scope

- Add a pure outline builder with import extraction, declaration kinds,
  source ranges, and type signatures.
- Use LSP `documentSymbol` ranges when available and deterministic source
  parsing otherwise.
- Confine reads to the project and admitted module roots and bound output.
- Expose the tool through all role allowlists.
- Pin the verified engine in `proof-skills`.

## Acceptance evidence

- `npm test` in `lean4-lsp-mcp` passes with an isolated `TMPDIR`.
- Real-file smoke on a production Lean source uses the live route and
  returns correct declaration kinds.
- `scripts/check-engine-pin`, `scripts/check-structure`, and the skill
  conformance audit pass in `proof-skills`.
- Focused proof-skills pytest selection passes from a path outside
  `.worktrees` (the integrity test excludes that path component).

## Distribution

- Engine: `6bd71200e888c8ceecc47fb797a421e15233a980`
- proof-skills branch: `work/lean-file-outline-20261209`
- Active integration line: `feat/wavef3-goedel-kimina-hammer` (non-default).
- Default `main` branches remain untouched.
