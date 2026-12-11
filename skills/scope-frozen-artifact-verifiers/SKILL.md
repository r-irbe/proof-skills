---
name: "scope-frozen-artifact-verifiers"
description: |
  USE FOR: repairing a preservation check that stops on a pinned manifest path or uncaptured criterion.
  DO NOT USE FOR: expanding read access after a denial or running historical helpers.
  TRIGGERS: frozen manifest, historical packet, allowlist, incomplete verification.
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
  - skill:audit-source-artifact-provenance
  successors:
  - skill:lean-doc-sync
metadata:
  version: "2"
  created: "2026-11-09"
  last_reviewed: "2026-12-11"
---

# Scope a verifier for frozen artifacts

## Routing

Use this skill when a preservation run stopped before it checked the full
manifest, or applied a property the original capture did not measure.

## Workflow

1. Preserve the executed checker, receipt, raw log and exit status. Locate
   the failed condition. Record which entries were checked and which remain
   unevaluated.
2. Compare the pinned manifest and original receipt as data. Enumerate
   each path's existing permitted scope, exact historical file or unknown
   location before opening contents. Honor metadata-only entries.
3. Confirm which properties the capture can establish, such as file kind,
   mode, size and digest. Keep later topology observations separate from the
   original evidence. Resolve changes to acceptance criteria with the owner.
4. If historical input is needed, obtain authority for the named files and
   use exact membership in the approved manifest. Keep historical helpers as
   data. Preserve exclusions for credentials and other protected inputs.
5. Write a new checker and output prefix. Reject unknown paths at preflight.
   Confirm the new checker's admitted read scope, runtime and timeout. Run that
   version, recheck the control inputs, and record completed roots and gates.
6. Retain the old failure beside the new result. Identify source revisions,
   producer and witness roles, and input and output digests. Attribute
   retained tests as received evidence when they were only hash-checked.

## Recovery & STOP

- Hold the result when any path falls outside admitted scope. Keep the
  denial and seek a scope decision for the exact file.
- Stop on a new failure and preserve its program and receipt. Give any
  authorized retry a new identity.
- Report only properties actually observed. Sequential reads support
  recorded identity comparisons. Cross-file atomicity and historical link
  topology require their own evidence.

## Handoffs

- Accept the pinned manifest, checker receipt and precise failed condition
  from `@audit-source-artifact-provenance`.
- Give `@lean-doc-sync` the old and new verdicts, omitted checks and
  outstanding decisions when the affected record is a Lean-facing release.

## See also

- [Lookup card](../../references/cards/scope-frozen-artifact-verifiers-tables.md)
- [Handbook](../../references/handbooks/scope-frozen-artifact-verifiers-handbook.md)
- [Historical file scope scenario](tests/historical-file-scope.yaml)
