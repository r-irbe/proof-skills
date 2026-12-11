---
name: "smoke-stdio-mcp-offline"
description: |
  USE FOR: one offline smoke of an installed MCP stdio launcher through initialization, a status call and EOF.
  DO NOT USE FOR: dependency installation, production activation or capability certification.
  TRIGGERS: MCP stdio, offline startup, launcher, EOF shutdown, dispatcher trace.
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
  successors:
  - skill:audit-source-artifact-provenance
metadata:
  version: "2"
  created: "2026-11-08"
  last_reviewed: "2026-12-11"
---

# Smoke-test an installed MCP stdio launcher offline

## Routing

Use this skill for an authorized, bounded startup check using installed
runtime dependencies. Record which operations the smoke exercises.

## Workflow

1. Inspect the documented launcher, entry-point selection, bootstrap
   conditions and startup effects. Inspect the candidate status tool before
   choosing it. Tool annotations alone do not establish its effects.
2. Resolve the runtime dispatcher and executable. Record launcher, runtime,
   dependency, artifact and selected checkout identities before the test.
   Check that startup will use already installed dependencies.
3. Reserve an owned evidence directory. Verify the approved offline sandbox
   with an inert executable. Give the server private writable state, a
   cleared explicit environment, read-only application inputs and a
   time-bounded owned process group.
4. Launch once. Retain full configured arguments and environment safely,
   plus raw stdout and stderr and both directions of the protocol exchange.
   Initialize using a supported protocol version, notify initialized, list
   tools and call the inspected read-only status endpoint if in scope.
5. Close stdin and record whether the owned process exits successfully
   without force. Recheck the selected artifact and source identities. If
   tracing is in scope, compare the actual process and network observations
   with the allowed launch, accounting for trace truncation.
6. Report exact runtime, protocol actions, shutdown and isolation exercised.
   Record unchecked tools and any missing source-to-build evidence separately.

## Recovery & STOP

- Stop before launch on missing dependencies, an installation trigger,
  unavailable isolation or a denied action. Retain the blocked preflight.
- On timeout, terminate only the owned process group and preserve raw
  evidence. Obtain separate authorization for changes or a wider run when
  they fall outside the smoke scope.
- If replies pass while the trace check fails, retain both. A known
  dispatcher exception needs exact executable and PID evidence. Keep any
  retrospective classifier and its extra-process controls with a separate
  verdict.

## Handoffs

- Receive the agreed launch and endpoint scope from the requesting operator.
- Send the exact lookup, runtime identity and observed artifact to
  `@audit-source-artifact-provenance` when the selected build needs attribution.

## See also

- [Lookup card](../../references/cards/smoke-stdio-mcp-offline-tables.md)
- [Handbook](../../references/handbooks/smoke-stdio-mcp-offline-handbook.md)
- [Pre-bootstrap stop scenario](tests/pre-bootstrap-stop.yaml)
