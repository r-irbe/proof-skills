---
name: smoke-stdio-mcp-offline-handbook
description: "Exercise an installed MCP launcher offline."
extracted_from: skills/smoke-stdio-mcp-offline/SKILL.md
---

# Exercise an installed MCP launcher offline

## Interpret a bounded result

Capture the runtime and launcher identities before execution. Probe isolation
without invoking the server. Declare the supported protocol revision, observed
methods and chosen status operation. Preserve replies, stderr and raw shutdown
outcome. A forced exit supports a startup or responsiveness observation only.
Keep stdout framing and stderr diagnostics distinguishable in the evidence.

If a dispatcher performs an expected same-PID re-exec, bind the exception to
the exact accepted dispatcher, executable, process ID and observed transition.
Preserve the original trace and verdict. Exercise any proposed classifier
with extra process, wrong PID, failed exec and ambiguous evidence controls.
A passing protocol exchange and a failed trace check describe separate
observations. Record host and dependency scope before anyone reuses the result.

## Quick lookup

### Table 1: Goal-Shape-First (`templates` Entry Point)

| Goal / Term Shape | Primary Tactic / Pattern | Canonical Recipe / Notes |
| :--- | :--- | :--- |
| The launcher can install missing dependencies | Check all startup prerequisites | Hold when runtime dependencies or isolation are missing. |
| A smoke checks one approved status endpoint | List operations reached | Report initialize, list, status and EOF as separate observations. |

### Table 2: Intent-First (`phrasebook` Entry Point)

| Intent | Recommended Pattern / Tool | Recipe |
| :--- | :--- | :--- |
| Bind results to a launcher | Record the actual executable chain | Keep full configured arguments separately from a potentially truncated trace. |
| Preserve startup evidence | Separate stdout, stderr and process status | Keep the original verdict on any timeout or failed shutdown. |

### Table 3: Error-to-Fix (`errors` Entry Point)

| Error / Bottleneck | Root Cause | Remediating Fix |
| :--- | :--- | :--- |
| A trace sees an extra executable | The configured runtime may be a dispatcher | Use exact process and executable evidence for any exception. |
| The launcher must be killed after EOF | Shutdown did not complete successfully | Terminate the owned group and report forced termination. |
