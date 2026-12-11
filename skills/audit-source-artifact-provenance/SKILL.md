---
name: "audit-source-artifact-provenance"
description: |
  USE FOR: tracing a stale test receipt from source and build output to the artifact a consumer loads.
  DO NOT USE FOR: certifying an entire dependency population or approving a repair.
  TRIGGERS: stale receipt, dirty source, packaged WASM, default loader, artifact hash.
tier: warm
runtime_targets:
- copilot-cli
- claude-code
- antigravity
- pi
- cursor
- gemini-cli
dispatch_targets: []
handoffs:
  predecessors:
  - agent:gateway
  - skill:smoke-stdio-mcp-offline
  successors:
  - skill:scope-frozen-artifact-verifiers
  - skill:lean-doc-sync
metadata:
  version: "4"
  created: "2026-11-08"
  last_reviewed: "2026-12-11"
---

# Audit source and artifact provenance

## Routing

Use this audit when an older build or test receipt may describe different
source, fixtures, or consumer artifacts. Establish which bytes were in use
before interpreting a changed digest.

## Workflow

1. Record the current policy and acceptance criteria. Read the checker and
   package scripts where they differ. Apply encoding and size checks to their
   declared file scopes and record conflicting rules.
2. Inventory the checkout HEAD, staged and unstaged edits, and relevant
   untracked files read-only. Compare the receipt's source and test hashes
   with working files and HEAD blobs. A test absent from HEAD may be local
   work. Attribute concurrent edits to their owner.
3. Follow the default consumer lookup through its wrapper. Hash the producer
   output, any comparison copy and the selected packaged artifact separately.
   Record the precise selection and build provenance evidence.
4. With authority to run a test, freeze inputs in an isolated directory. Use
   current policy to set an independent expected result. Exercise the real
   wrapper with unchanged lookup settings. Capture command, runtime, fixture
   and exit status, inspect the complete log, and recheck the input digests.
   An injected-artifact test covers only the injected case.
5. Record identity findings, observed behavior, and open acceptance
   requirements. Before proposing promotion, require build-to-package
   provenance tied to the current source and test manifest. Compare any
   proposed patch with the current base to preserve intervening changes.

## Recovery & STOP

- Preserve dirty work and original receipts. Stop at a denied operation or
  missing authority for a test. Continue identity analysis using admitted data.
- If lookup cannot be observed, record it as unresolved. Separate setup
  failure and reproduced behavior from byte differences.
- If the old receipt covers a retired criterion, keep it with its original
  outcome and record the current criterion for review.

## Handoffs

- Receive a bounded runtime receipt from `@smoke-stdio-mcp-offline` when
  it identifies an artifact whose build provenance is open.
- Send a pinned preservation manifest and the failed criterion to
  `@scope-frozen-artifact-verifiers` when the checker stopped on scope.
- Send confirmed identities, tested behavior and evidence limits to
  `@lean-doc-sync` when a Lean-facing release record needs correction.

## See also

- [Lookup card](../../references/cards/audit-source-artifact-provenance-tables.md)
- [Handbook](../../references/handbooks/audit-source-artifact-provenance-handbook.md)
- [Receipt and loader scenario](tests/receipt-and-loader.yaml)
