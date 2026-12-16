---
name: audit-source-artifact-provenance-handbook
description: "Reconcile a source receipt with the selected package."
extracted_from: skills/audit-source-artifact-provenance/SKILL.md
---

# Reconcile a source receipt with the selected package

## Evidence to retain

Make one row per identity. For a source or fixture record the path, exact
revision, working digest and corresponding committed blob if available. For
a build output record the input manifest, toolchain, build command and output
digest. For a delivered artifact name the packaged member and its digest.
For a consumer observation record the wrapper, lookup settings and selected
artifact. Two rows may share bytes while retaining different provenance.

An independent reviewer can replay the current default loader with admitted
inputs. Keep the legacy result, current result and any injected control.
When a local regression file is missing from HEAD, preserve it with its
owner and report that a clean clone did not contain it. If a baseline
needed for attribution is absent, identify the missing input and hold the
source-to-package claim.

## Quick lookup

### Table 1: Goal-Shape-First (`templates` Entry Point)

| Goal / Term Shape | Primary Tactic / Pattern | Canonical Recipe / Notes |
| :--- | :--- | :--- |
| A green receipt predates a build or packaging change | Compare four identities | Record source and fixture, build output, bundled member and loader choice. |
| A test used an injected artifact | Exercise the default lookup | Preserve the injection as a separate control. |

### Table 2: Intent-First (`phrasebook` Entry Point)

| Intent | Recommended Pattern / Tool | Recipe |
| :--- | :--- | :--- |
| Preserve local regression coverage | Inventory tracked and untracked files | Keep the test and working digest, and record its absence from the commit. |
| Separate audit from promotion | File the identities and observed outcomes | Assign open build or review checks to the responsible owner. |

### Table 3: Error-to-Fix (`errors` Entry Point)

| Error / Bottleneck | Root Cause | Remediating Fix |
| :--- | :--- | :--- |
| Current digest differs from the receipt | Two revisions or representations are mixed | Identify the current bytes and test behavior under the current criterion. |
| The log tail reports zero tests | The wrapper only displays its final phase | Read the complete log and report which phase actually ran tests. |
