---
name: "smoke-stdio-mcp-offline-tables"
description: "Layer-1 fast 3-table lookup card auto-extracted from references/handbooks/smoke-stdio-mcp-offline-handbook.md."
generated_from: "references/handbooks/smoke-stdio-mcp-offline-handbook.md"
skill_ref: "skills/smoke-stdio-mcp-offline/SKILL.md"
---

# `smoke-stdio-mcp-offline` -- Fast 3-Table Lookup Card (Layer 1)

> Auto-generated from [`../handbooks/smoke-stdio-mcp-offline-handbook.md`](../handbooks/smoke-stdio-mcp-offline-handbook.md) by `scripts/lean/compile_handbook_tables.py`.
> Read this compact card first during interactive proving; open the Layer-2 handbook only when deep derivations or annexes are needed.

## 1. Goal-Shape -> Tactic / Template

| Goal / Term Shape | Primary Tactic / Law | Template / Notes |
| :--- | :--- | :--- |
| The launcher can install missing dependencies | Check all startup prerequisites | Hold when runtime dependencies or isolation are missing. |
| A smoke checks one approved status endpoint | List operations reached | Report initialize, list, status and EOF as separate observations. |

## 2. Intent -> Recipe Phrasebook

| Intent | Recommended Pattern / Tool | Recipe |
| :--- | :--- | :--- |
| Bind results to a launcher | Record the actual executable chain | Keep full configured arguments separately from a potentially truncated trace. |
| Preserve startup evidence | Separate stdout, stderr and process status | Keep the original verdict on any timeout or failed shutdown. |

## 3. Error / Bottleneck -> Fix

| Error / Bottleneck | Root Cause | Remediating Fix |
| :--- | :--- | :--- |
| A trace sees an extra executable | The configured runtime may be a dispatcher | Use exact process and executable evidence for any exception. |
| The launcher must be killed after EOF | Shutdown did not complete successfully | Terminate the owned group and report forced termination. |
