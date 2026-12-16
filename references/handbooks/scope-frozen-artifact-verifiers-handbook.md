---
name: scope-frozen-artifact-verifiers-handbook
description: "Review the scope of a frozen-artifact verifier."
extracted_from: skills/scope-frozen-artifact-verifiers/SKILL.md
---

# Review the scope of a frozen-artifact verifier

## Approved coverage record

For every manifest entry retain the configured scope, the exact expected
path, the observed path resolution and the captured properties to compare.
Before reading contents, account for entries already admitted, named
historical exceptions, metadata-only checks and unresolved paths. Obtain
a scope decision for each unresolved entry needed by the follow-up.
If block handling matters, record the failing criterion and remaining
manifest entries with the original verdict.

The capture governs the comparison. A size and digest check can establish
captured byte identity. An inode or link count observed today supports a
present-day topology statement. Document the later observation separately
unless the original capture also measured it. Maintain an exclusive record
for each verifier revision and keep the previous receipts intact.

## Quick lookup

### Table 1: Goal-Shape-First (`templates` Entry Point)

| Goal / Term Shape | Primary Tactic / Pattern | Canonical Recipe / Notes |
| :--- | :--- | :--- |
| A verifier stops on a historical path | Account for the whole manifest | Identify admitted entries, exact exceptions and unresolved paths. |
| An assertion requires properties absent from the capture | Ask for the intended criterion | Retain the original criterion and later measurements separately. |

### Table 2: Intent-First (`phrasebook` Entry Point)

| Intent | Recommended Pattern / Tool | Recipe |
| :--- | :--- | :--- |
| Rerun a corrected scope | Pin the files and new verifier | Approve exact entries and label the output as a separate run. |
| Explain a partial result | List exercised roots and unchecked gates | Keep the prior outcome and document the new coverage. |

### Table 3: Error-to-Fix (`errors` Entry Point)

| Error / Bottleneck | Root Cause | Remediating Fix |
| :--- | :--- | :--- |
| Read denied before digest comparison | Required input is outside the allowed scope | Retain the stop and seek authority for the exact required file. |
| New inode criterion fails on a byte-identical file | Current topology and captured identity differ | Report the two observations and assign the criterion decision. |
