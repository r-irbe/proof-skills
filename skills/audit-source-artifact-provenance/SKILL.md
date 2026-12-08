---
name: "audit-source-artifact-provenance"
description: "Audit stale diagnostic or WASM acceptance receipts: distinguish HEAD, dirty source, untracked regression tests, generated binaries and packaged consumer artifacts; reproduce drift through the real default loader without overwriting WIP."
version: 3
created: "2026-11-08"
updated: "2026-11-08"
---
## When to Use
Use when old green test receipts refer to source or generated artifacts that may differ from a current consumer checkout. First attribute identities; do not infer that byte drift is a behavioral bug.

## Procedure
1. Resolve current normative documentation and actual scoped policy before interpreting CI. Stale strict-ASCII comments or grep predicates are not authority to ban ordinary Unicode: distinguish dangerous-character/density controls and explicit machine-file scopes from blanket restrictions.
2. Obtain approval for execution beyond audit scope. Inventory HEAD, tracked status and relevant untracked files using read-only Git; preserve existing WIP.
3. Compare old recorded hashes against current working files and HEAD blobs. Missing HEAD blobs may mean untracked tests rather than committed upstream changes.
4. Identify the consumer's actual artifact lookup order, wrapper and packaged binary. Hash producer output, prototype copy and canonical packaged artifact separately; matching labels or mtimes are insufficient.
5. Diff older prototypes against the current base before porting; isolate intended fixes from newer behavior a whole-file overlay would erase.
6. Write independent expectations from current policy and generic negative controls. Probe the real wrapper with identified artifacts, then confirm failure through its actual default loader without injected instances.
7. Use existing runtimes, private allowlisted home/cache/temp paths and bounded direct logs. Retain intended RED, distinguish setup failures from policy failures and recheck input hashes afterward.
8. Require a frozen source/test manifest, fresh reproducible build-to-package provenance and appropriate independent review before promotion. A stale CI/policy mismatch requires alignment, not restoration of an obsolete restriction. Keep canonical adoption separate.
## Pitfalls
- A tracked-clean checkout may still contain untracked regression tests that a HEAD-only clone omits.
- A green comparison binary does not prove that current source built it or authorize copying it into canonical data.
- A prototype whole-file overlay can silently revert newer readiness, lifecycle, context or launcher fixes.
- Artifact-injected tests alone do not establish what the default production loader actually selects.
- Concurrent owner commits are observations to preserve and attribute, not changes made by the audit.
- Read current CI contracts as well as package scripts: successful normal build/tests may coexist with failing size, encoding, runtime-matrix or formal-proof gates. A reproduced baseline failure attributes it but does not waive it.
- A text-encoding invariant applied recursively to a packaged ELF is a representation mismatch. Contract revisions need owner approval; do not silently use binary skipping, since NUL/invalid UTF-8 in source could bypass it.
- A source/evidence reviewer who only inspected receipts has not independently rerun tests, rehashed artifacts or certified the whole dependency population. Preserve that distinction in the verdict.
- Build wrappers may display only final log lines: a zero-test doctest tail is not the full native test count. Inspect the underlying complete log before reporting totals.
## Verification
1. Receipts identify exact runtime, wrapper, binary, fixtures, direct return codes and before/after input hashes.
2. The current default-loader failure is reproduced rather than inferred from file differences.
3. Required acceptance remains open if source-to-artifact provenance, current tests or repair review is missing.