---
name: "audit-source-artifact-provenance-tables"
description: "Layer-1 fast 3-table lookup card auto-extracted from references/handbooks/audit-source-artifact-provenance-handbook.md."
generated_from: "references/handbooks/audit-source-artifact-provenance-handbook.md"
skill_ref: "skills/audit-source-artifact-provenance/SKILL.md"
---

# `audit-source-artifact-provenance` -- Fast 3-Table Lookup Card (Layer 1)

> Auto-generated from [`../handbooks/audit-source-artifact-provenance-handbook.md`](../handbooks/audit-source-artifact-provenance-handbook.md) by `scripts/lean/compile_handbook_tables.py`.
> Read this compact card first during interactive proving; open the Layer-2 handbook only when deep derivations or annexes are needed.

## 1. Goal-Shape -> Tactic / Template

| Goal / Term Shape | Primary Tactic / Law | Template / Notes |
| :--- | :--- | :--- |
| A green receipt predates a build or packaging change | Compare four identities | Record source and fixture, build output, bundled member and loader choice. |
| A test used an injected artifact | Exercise the default lookup | Preserve the injection as a separate control. |

## 2. Intent -> Recipe Phrasebook

| Intent | Recommended Pattern / Tool | Recipe |
| :--- | :--- | :--- |
| Preserve local regression coverage | Inventory tracked and untracked files | Keep the test and working digest, and record its absence from the commit. |
| Separate audit from promotion | File the identities and observed outcomes | Assign open build or review checks to the responsible owner. |

## 3. Error / Bottleneck -> Fix

| Error / Bottleneck | Root Cause | Remediating Fix |
| :--- | :--- | :--- |
| Current digest differs from the receipt | Two revisions or representations are mixed | Identify the current bytes and test behavior under the current criterion. |
| The log tail reports zero tests | The wrapper only displays its final phase | Read the complete log and report which phase actually ran tests. |
