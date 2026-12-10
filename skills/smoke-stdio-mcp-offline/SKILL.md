---
name: "smoke-stdio-mcp-offline"
description: "Run one bounded real stdio MCP launcher smoke offline: initialize/tools/list/read-only status/EOF shutdown; prevent bootstrap, isolate state and network, verify executable dispatcher chains and preserve raw harness failures."
version: 1
created: "2026-11-08"
updated: "2026-11-08"
---
## When to Use
Use when an operator authorizes a real MCP startup smoke with installed runtime/dependencies, not a build, installation, production host activation or full tool certification. Stop at unmet prerequisites or denied actions; do not infer delegation, mutation or acquisition authority.

## Procedure
1. Read server contracts, documented launcher, bootstrap conditions, actual selected entrypoint, startup constructors, stdio framing and candidate status-tool implementation. Read-only annotations alone are not sufficient to approve a tool.
2. Check installed runtime and exact dependencies without executing the launcher. Resolve both a runtime dispatcher and its actual executable where possible, and record their identities before launch. Stop rather than bootstrap missing dependencies.
3. Obtain applicable guard approval and create an exclusively owned evidence lab. Record a spec, artifact/source/runtime identities and selected checkout/index state before executing.
4. Use an available approved OS sandbox with disabled external network, read-only server/runtime mounts, private workspace/home/state/SHM, cleared explicit environment and bounded owned process lifecycle. First probe sandbox capability with an inert executable; stop if unavailable.
5. Launch the documented command once, optionally instrumented with process/network tracing. Set a sufficient trace string bound and preserve the exact argv/environment separately. Capture raw stdout/stderr and bidirectional protocol messages.
6. Sequentially initialize with supported protocol, notify initialized, list tools and execute one source-inspected read-only status request. Verify identity, schemas/population as appropriate and non-error status. Do not open files, start proof/compiler sessions or query remote tools unless separately authorized.
7. Close stdin, require unforced successful exit, and terminate only the owned process group if necessary. Preserve timeout/failure evidence; do not start another server silently.
8. Inspect the process/network trace and recheck selected source/index/artifact snapshots. Classify exact verified same-PID OS dispatcher re-exec separately from unexpected executable startup.
9. If a harness assumption was wrong, preserve the original code/result/trace. Add a strict retrospective classifier with synthetic negative cases and a separately labeled assessment; do not rewrite a failed receipt into a green historical run.
10. Report exactly which launcher/runtime/artifact and protocol operations were tested, shutdown behavior, isolation differences, unresolved limits and unchanged-source scope. Stop at the authorized smoke boundary.

## Pitfalls
- A second exec can be a legitimate distribution dispatcher into the actual runtime; permissively allowing arbitrary extra processes is not a safe correction.
- A protocol PASS and a raw harness FAIL can coexist. Explain the supported diagnosis and preserve both records rather than hiding the mismatch.
- Node version strings, prebuilt-entry mtime checks and one sandboxed host path do not establish minimum-runtime compatibility, source-to-build provenance, Lean correctness or all-host portability.
- A default strace string bound may truncate argv. Preserve full configured argv separately and do not claim the trace independently reconstructs every argument byte.
- Do not run a launcher with missing dependencies when it auto-installs. Do not inherit credentials or expose an entire home directory merely to simplify startup.
- No repeated launch solely to obtain green output, no fallback execution after a guard denial and no canonical repair without the applicable source-change authority.

## Verification
1. Raw initialize/list/status responses match the captured stdout, and the EOF shutdown is successful and unforced.
2. Process/network trace has no unexpected executable chain or external-network activity; any dispatcher exception is exact and evidenced.
3. Selected before/after source, artifact and index snapshots agree; no broad whole-filesystem equality claim is made.
4. Original failure evidence remains immutable when a separate retrospective assessment is needed; classifier negative cases reject extra/wrong-PID/failed/ambiguous execs.
5. Final report distinguishes runtime observations, author tests, independent review, untested capabilities and separate deployment/commit permissions.