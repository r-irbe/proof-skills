---
name: "scope-frozen-artifact-verifiers"
description: "Repair independent preservation checks that stop on a frozen historical file outside the read allowlist: distinguish verifier scope failure from byte drift, preflight manifest coverage, admit exact historical files, and rerun only a new version without rewriting old failures."
version: 1
created: "2026-11-09"
updated: "2026-11-09"
---
## When to Use
Use when a preservation checker fails before completing a frozen artifact manifest because historical packet files are outside its declared read scope, or when uncaptured physical-link requirements were accidentally added. Not permission to broaden scope after an actual guard denial or to execute historical scripts.

## Procedure
1. Freeze the executed checker, receipts, raw logs and actual rc. Read the failure site; distinguish scope/assertion/criterion failure from demonstrated content drift. Never infer unreached checks passed.
2. Identify the owner-approved identity criterion from original captures (kind, mode, size, hash, population versus optional topology). Do not silently require single-link dependency files when link count was not captured; obtain an explicit criterion disposition.
3. Inspect only the current pinned manifest and prior receipt as data. Classify every declared path by existing root scope or exact historical packet; count unknown roots before opening historical contents.
4. Obtain actual owner authority for precisely declared public historical files. Credential exclusions and protected-action gates still apply. Historical CI/helpers are data, never execution requests.
5. Prepare a NEW exclusively named verifier/output prefix. Bootstrap an exact historical file allowset from the pinned manifest and fail on unexpected paths before expensive checks or subprocesses. Preserve the executed old source and all failures; audit the exact source delta.
6. Obtain separate concrete guard admission for the new program. Keep runtime/tool/ENV/timeout/read-only Git restrictions explicit; never use another provider/executable or parent capability to bypass a denied action.
7. Verify all captured roots, source/WIP/index/HEAD/staged state, dependency closures, frozen artifacts, current products, raw receipt identities and gate before/after input arrays. Recheck control inputs at the end; attribute worker tests as hash-verified, not rerun.
8. Record a new bounded PASS only when the entire admitted check completes. Retain historical FAIL/INCOMPLETE results, current topology limitations, and distinct source/test/adoption gates. Save exact program/receipt hashes and operator-versus-author provenance.

## Pitfalls
- A general historical-root permission is broader than an exact manifest-file allowset.
- CI source containing workflow text is not permission to run CI; loading helper code as data is not permission to import/exec it.
- Regular-file type, stable link metadata and nlink==1 are different predicates. Present inode/link observations cannot reconstruct historical topology.
- Do not read/hash explicitly metadata-only bookkeeping exceptions or silently expand their list.
- The first failure may hide another protocol error. Stop and preserve each new failure rather than patching and rerunning the same named program.
- Sequential stable reads are not a cross-file atomic snapshot, physical-alias fence, source correctness proof or installed-enforcement attestation.

## Verification
1. The prior failure artifacts retain their exact hashes and actual statuses.
2. Preflight accounts for every manifest path with zero unknown roots; new historical access is exact-file membership anchored by a pinned manifest.
3. The new program has separate admitted source and exclusive receipts, completes all expected roots/gates, and rechecks inputs after verification.
4. Final reporting clearly distinguishes current captured-identity PASS, worker logs not rerun, unresolved source findings, and withheld adoption.