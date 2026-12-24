
For rules of maintenance and the underlying philosophy of these guardrails, see [`references/contributing.md`](references/contributing.md).

# GUARDRAILS

### 1. Agent Handoff, Routing, and Context
- GT-01: FAIL: Does the delegated work themselves "to save a delegation" -> REMEDY: Delegate; the gateway routes, domain skills execute
- GT-02: FAIL: Picks a broad skill when a specific one exists -> REMEDY: Match the most specific dispatch target
- GT-03: FAIL: Retries a failed delegation instead of escalating -> REMEDY: Escalate or hand off after failure, do not loop
- GT-04: FAIL: Ignores context-collapse signals -> REMEDY: Surface degradation; recommend a fresh session
- GT-05: FAIL: Skips the per-task tracker update -> REMEDY: Update the tracker as part of the handoff

### 2. Proof Strategy, Syntax & Execution
- GT-06: FAIL: Writes 3-5 tactics before reading diagnostics -> REMEDY: One tactic at a time, gated on `done`/diagnostics
- GT-07: FAIL: Chases a linter warning while an unsolved-goals error is open -> REMEDY: Error-priority order (G-3, G-4): errors before warnings
- GT-08: FAIL: Fills helper-lemma `sorry`s before touching the target theorem -> REMEDY: Target theorem first; helpers only as reached
- GT-09: FAIL: Declares success while a `sorry` remains -> REMEDY: Verify pass: no `sorry`, no error, diagnostics re-read
- GT-10: FAIL: Fights `motive is not type correct` with more `rw` instead of generalising -> REMEDY: Generalise-then-instantiate (G-9)
- GT-11: FAIL: Retries `rw` with "pattern not found" on goals whose summand contains a non-reducible type synonym or a semireducible definition - the matcher runs below default transparency and cannot unfold these -> REMEDY: `simp only` with the exact lemma list, then `exact` the residual identity; supply bare commutation lemmas as terms (they loop as simp lemmas); probe goal shapes with live LSP `plainGoal` queries, never file-polluting `trace_state` or `sorry` placeholders

### 3. Code Review & Auditing
- GT-12: FAIL: Rewrites the proof inline instead of suggesting changes -> REMEDY: Review produces findings, not silent rewrites
- GT-13: FAIL: Approves at L4 without confirming L1/L2 passed -> REMEDY: Checklist order is mandatory: L1 → L2 → L3 → L4
- GT-14: FAIL: Misses vacuous-truth L3 failures behind a clean `aesop` close -> REMEDY: Inspect what `aesop` actually closed, not just that it closed
- GT-15: FAIL: Cites a pitfall without quoting line numbers or the source rule -> REMEDY: Every finding carries location + rule reference
- GT-16: FAIL: Accepts an "independent routes" claim without checking it - when a project claims two or more independent proofs of one theorem, the routes may share machinery (imports, helper lemmas, substrate definitions) -> REMEDY: Before repeating an independence claim in a verdict, verify the routes share no machinery; a shared-lemma discovery downgrades the claim to "partly independent" in the review record

### 4. CI, Enforcement, & Golfing
- GT-17: FAIL: Silently retries a blocking failure -> REMEDY: A hard-gate failure halts; escalate, do not retry
- GT-18: FAIL: Downgrades a hard gate to a soft one to "unblock progress" -> REMEDY: Gate severity is frozen during a campaign
- GT-19: FAIL: Runs `enforce_all.sh` when a single script would have answered the question -> REMEDY: Run the narrowest gate that answers the question
- GT-20: FAIL: Skips the structured-result emit step -> REMEDY: Emit the structured result; skipping = incomplete

### 5. Pull Request & Upstream Hygiene
- GT-21: FAIL: Trusts a green gate whose generated probe/scan manifest is stale - newly registered modules or targets are silently unscanned, and a summary can be clean while whole namespaces went unscanned -> REMEDY: After registering new targets, regenerate generated probe scripts and rerun before quoting the result; treat per-item coverage gaps inside the gate's own report as findings, not noise; close unexplained gaps with a targeted spot-check (e.g. a single-declaration `#print axioms` probe) before declaring the gate clean
- GT-22: FAIL: Scores soft gates before hard gates pass -> REMEDY: Hard gates first; soft scores are conditional on them
- GT-23: FAIL: Persists a `Q_score` that includes a failed hard gate -> REMEDY: A failed hard gate invalidates the score
- GT-24: FAIL: Re-implements an enforcement check inline instead of calling `@lean-verification-gate` -> REMEDY: Call `@lean-verification-gate`; do not fork checks
- GT-25: FAIL: Skips the regression delta against the prior milestone -> REMEDY: Every score carries a delta against the previous one

### 6. Architecture & Toolchain Bisection
- GT-26: FAIL: Skips the Persist step -> REMEDY: Persist is mandatory across all stateful workflows
- GT-27: FAIL: Over-annotates stable modules -> REMEDY: Annotation budget goes to unstable surfaces
- GT-28: FAIL: Re-runs `lake build` instead of escalating on third failure -> REMEDY: Same-error x3 -> STOP and escalate
- GT-29: FAIL: States an existential or a bound instead of the exact numeric answer -> REMEDY: Answer form must match the requested form exactly
- GT-30: FAIL: Introduces `native_decide`, `decide!`, or `decide +native` (`Lean.ofReduceBool`) in a proof or template -> REMEDY: Strictly banned (`rule-lean-no-native-decide`); use `decide +kernel`, `bv_decide` (where SAT certificate is kernel-checked), `rfl`, `norm_num`, or `kernel_decide`

### 7. Knowledge Synthesis & Zettelkasten
- GT-31: FAIL: Leaves a computational `decide +kernel` finite-witness check permanent when a general structural theorem was requested -> REMEDY: File and prove the structural `forall` follow-up theorem
- GT-32: FAIL: Reaches for kernel `decide` at a scale that blows `maxRecDepth`, then gives up -> REMEDY: Scale-check before `decide`; fall back to structural proof
- GT-33: FAIL: Papers a gap with `sorry` -> REMEDY: `sorry` is a hard gate failure, never a submission state
- GT-34: FAIL: Over-polishes fleeting notes (defeats the speed of capture) -> REMEDY: Fleeting = fast; polish happens at promotion
- GT-35: FAIL: Promotes 1-2-note clusters to permanent notes -> REMEDY: Promotion needs a genuine cluster
- GT-36: FAIL: Creates permanent notes without back-linking the sources or marking them `superseded` -> REMEDY: Back-links and supersession marks are part of the note
- GT-37: FAIL: Silently resolves a contradiction instead of flagging it for SDR -> REMEDY: Contradictions are flagged, never silently resolved
- GT-38: FAIL: Skips `_index.md` and `_tags.md` updates so the graph view rots -> REMEDY: Index updates are part of the write path
- GT-39: FAIL: Picks the first framing encountered -> REMEDY: Enumerate competing framings before choosing
- GT-40: FAIL: Merges contested terms -> REMEDY: Keep contested terms separate until resolved
- GT-41: FAIL: Omits citations for "obvious" nodes -> REMEDY: Every node carries its citation
- GT-42: FAIL: Rewrites instead of annotating -> REMEDY: Feedback annotates; it does not rewrite
- GT-43: FAIL: Omits rubric anchors -> REMEDY: Findings anchor to rubric items
- GT-44: FAIL: Bundles many findings into one comment -> REMEDY: One finding per comment

### 8. Build Systems & Toolchain Governance
- GT-45: FAIL: Re-runs `cmake --preset release` on every build -> REMEDY: Reuse the configured build; rebuild only on config change
- GT-46: FAIL: Links only stage1 and forgets stage0 -> REMEDY: Both stages link
- GT-47: FAIL: Pins only `lean-toolchain` and forgets the three sibling files -> REMEDY: Pin all four sibling files together
- GT-48: FAIL: Declares success on a green `lean --version` without checking `lake env lean --version` -> REMEDY: Both version probes must agree before handoff
- GT-49: FAIL: Hands off to `@lean-proof` while the two `--version` commands disagree -> REMEDY: Resolve the toolchain mismatch before handoff

### 9. HITL Triggers & Operational Compliance
- GT-50: FAIL: Treats destructive-command approvals as reusable prose, or HITL rulings as free text -> REMEDY: Destructive commands require single-use sha256+TTL approval ledger records; HITL gates are JSON-schema-typed packets (approve/reject/defer)
- GT-51: FAIL: Ships a gate that lacks one of the four quality properties, or claims enforcement without a binding control -> REMEDY: Every gate must be machine-verifiable, bounded (numeric threshold), committed (evidence recorded), and rollback-safe - else advisory; mark each rule `runtime-enforceable: Y\|N` with a named binding control; advisory→blocking promotion requires a 30-day clean baseline
- GT-52: FAIL: Treats a mandatory-read bypass as an invisible exception, or records rationale only in prose -> REMEDY: Bypasses are first-class auditable events: canonical syntax, JSONL audit row written before the call returns, per-row PR review, repeat-offender escalation; encode why-provenance in `Lore-*`-style commit trailers for machine queryability
- GT-53: FAIL: Conflates capability tiers into one enum, or gates irreversible actions with re-runnable checks -> REMEDY: Capability tiers are distinct newtypes per surface over a base ladder; irreversible actions fail closed with signed risk-acceptance; environment scrubbing re-opens threat surfaces - prefer per-subject opt-in with dual-digest audit rows (extends GT-50)
- GT-54: FAIL: Reads a passing check as closure, or treats a frozen measured NO-GO as liftable by offline work -> REMEDY: Passing checks are telemetry, never closure; a frozen measured NO-GO is TERMINAL and lifts only through named human acts (SEAL + powered IRB study + sealed rerun)
- GT-55: FAIL: Grants a governance tool authority by default, or lets it judge its own output -> REMEDY: Governance-tool lifecycle: staged authority promotion (warn-first → blocking ratchet after 3 clean rounds, human `--strict` opt-in); honesty-wall "WHAT THIS IS NOT" headers; approval-language denylist with negation exceptions; falsifier non-vacuity proofs (rejects adversarial auto-approve AND accepts well-formed input); worker contracts stdlib-only, no I/O/randomness/network
- GT-56: FAIL: Lets one artifact affirm what another denies, or leaves human escalation unnamed -> REMEDY: Layered denial: no single artifact may affirm what another denies; human acts are named and scarce (SEAL, HITL ratification, paste-into-ledger); analysis/execution separated by repo layout; provenance to the byte (filenames carry UTC/host/SHA/dirty)
- GT-57: FAIL: Installs a hard barrier without naming its mandate, or lets eager sealing/clamping stop all progress -> REMEDY: Barrier proportionality: hard stops (terminal NO-GO, frozen clamp, no-bypass block) are reserved for the subset mandated by regulation, procedure, or law - every hard barrier must cite its mandate in a barrier registry, and an unjustified hard barrier is itself a defect. Everywhere else the design is fail-open with compensating controls: provisional continuation in a quarantined scope (no protected-path writes, reversible, enhanced audit trail), reduced blast radius, additional review. Blocked ≠ stopped (scopes GT-54/55/56)
- GT-58: FAIL: Leaves human-approved work stalled behind a gate, or uses promotion timeouts by default -> REMEDY: Continuity under approval: once a human approves via the HITL gate, a stalled pipeline is a defect - approved-but-blocked items carry escalation SLAs with named owners and auto-escalate on expiry. Promotion timeouts are the exception, not the mechanism: use them sparingly, only where a rule class explicitly defines them (e.g. GT-55's ratchet), never as a generic barrier. Where continuation is safe, proceed provisionally with the compensating controls of GT-57 and reconcile at the gate
- GT-59: FAIL: Lets capability expansion ride on prose rules, scalar trust scores, or untraceable overrides -> REMEDY: Capability-governance baseline: append-only ADR ledger at a fixed root with irreversible gate progressions; `CAPABILITY_EXPANSION = always_hitl` behind a static reversible-op whitelist; bash-only-first action surface - a specialized tool must justify a ≥5% task-success uplift; a ~100-line minimal-agent reference keeps the floor honest; operator overrides mint verifiable receipts (Blake3) that become audit rows; trust stays a composite vector with per-dimension vetoes, never a scalar
- GT-60: FAIL: Lets a gate pass by exiting 0 on its error path, or syncs gate outcomes nowhere -> REMEDY: Enforcement parity: a gate is a gate only when its failure path denies - gate errors and config failures must DENY (fail-closed BLOCK exit code), violation events must land in an event log with a gate→HITL sync queue, and the stub confession ("not yet fully implemented") is a defect class of its own; parity CI replays gate invocations against fixtures so an exit-0 stub cannot masquerade as enforcement
- GT-61: FAIL: Treats a status string as a validation event, or audits one trust regime and assumes the other -> REMEDY: Two-regime validation: EXECUTED validation lives only in gate/council ledgers (verbatim decision_source with timestamp + named approver, last_validated dates, canonical-flip flags, staged pending_actions, implementation_state); status strings (validation_status: pending/validated) are PLEDGES with zero executions unless bound to a ledger row - audit both regimes independently, never infer one from the other
- GT-62: FAIL: Lets a pipeline stage run out-of-order, or authors from unaccepted inputs -> REMEDY: Pipeline-as-permissions: each stage's tool REFUSES to run before its gate - an ADR moves proposed -> accepted only behind a recorded human decision_signoff; specs are authored only from ACCEPTED ADRs; tasks enforce the AC <-> design-component <-> TASK isomorphism with [Fit:] thresholds; eval dispatch fails closed on unbound cases
- GT-63: FAIL: Trusts a single-threshold gate to carry both publication and acceptance, or treats a council score as authority -> REMEDY: Calibrated two-band council gates: Gate A (publish, lower threshold) and Gate B (council, higher threshold) are distinct decisions - the verdict is a SIGNAL, a named human decision_signoff decides, minority-veto Devil's-Advocate aggregation is recorded in an immutable COUNCIL-VERDICT, and a good-faith revision may LOWER a score (never inflate it)
- GT-64: FAIL: Lets a measurement slice grow product surface, or measures against a moving baseline -> REMEDY: The golden-path invariant: a measurement harness declares ONE frozen path (frozen corpus + trace + qrels; a fixed manifest) and MEASURES against named baselines (e.g. full-read B0 and tuned-RAG B1) - everything outside the golden path is a test, a falsifier, or an evidence doc, never new product surface; value = reproducible measurement, not feature volume
- GT-65: FAIL: Runs multi-lane campaigns without a stall detector, or treats lane silence as progress -> REMEDY: Corpus-wide stall detection: every multi-lane campaign carries a heartbeat-based stall detector that (a) flags any lane with no progress for 2 hours, (b) reads the heartbeat timestamps from turn-state.json, (c) escalates to HITL when 2+ lanes stall simultaneously - a lane's silence is not progress, it is a defect
- GT-66: FAIL: Leaves `@[deprecated]` compatibility shims in `.lean` files after renaming misnomers -> REMEDY: Delete retired or mathematically inaccurate identifiers cleanly across the corpus and package mirrors (`0` `@[deprecated]` in `.lean` source), record `Retired -> Canonical (Rationale)` mappings in an external Markdown ledger (`docs/tracking/terminology-rename-ledger.md`), and regenerate `#print axioms` probe manifests (`axiom_audit.py --generate-script`) immediately
- GT-67: FAIL: Uses coined/spliced mathematical terminology, blurs proof provenance, or cites unexecuted external checkers -> REMEDY: Verify eponymous terms and `.bib` metadata against primary publisher records (`paper_supplement_audit.py`); separate proof provenance into three explicit tiers (1: upstream `Mathlib`/`Cslib`; 2: adapted ports with preserved SPDX notices + newly proved classical bridges; 3: novel domain theorems & synthesis); cite only verification tools physically executed on the final artifact (`Lean.Kernel.Environment.replay`, `Lean.collectAxioms`)
- GT-68: FAIL: Solves recurring multi-line proof obligations with copy-pasted local tactic blocks instead of upgrading shared tooling -> REMEDY: Harvest recurring algebraic, `Finset.sum`, matrix, sup-norm, quotient, and finite-domain obligations into `packages/altproof/` (`AltProof.Closers` + `elegance?`) and tree-shaking/audit edge cases into `lean-lsp-mcp` (`tree_shake.ts`) and `paper_supplement_audit.py` so every campaign compounds shared capabilities
- GT-69: FAIL: Launches unbounded parallel heavy builds (`lake build`, `cmake --build`, `cargo build`, `superopt` workers) directly without host-resource admission or memory gating -> REMEDY: Route heavy workloads through the best available admission path: (1) `r-irbe/pi-fleet` (`rguard <cmd>` or `resource-gate run --class <work_class> -- <cmd>`, configured via `~/.config/pi-fleet/resource-gate.json` or `HOST_RESOURCE_CONFIG`; use `--pid <owner-pid>` with standalone `acquire`; built-in classes: `lake_build`, `cpp_build`, `rust_build`, `superopt`, `llm_worker`, `playground_api`, `generic`); (2) `r-irbe/lean4-lsp-mcp` `lean_build` (pass-through unless `HOST_RESOURCE_MEM_FLOOR_GB` is set; `LEAN_BUILD_WAIT_MS` defaults to `0`, returning immediately unless set `> 0`; requires a `tools/lean-lsp-mcp` pin that includes `waitForHostMemory`); or (3) `r-irbe/pi-harness-bridge` (`harness-bridge build init` -> `scripts/build-guard.sh` with `BUILD_WAIT_FOR_MEMORY=1`, local-only and not coordinated with `host-resource-lease/1`). Cross-tool coordination with `lean4-lsp-mcp` and `loomdb` requires `HOST_RESOURCE_MEM_FLOOR_GB` (and `HOST_RESOURCE_GATE_DIR` / `HOST_RESOURCE_MEM_RESUME_GB` if customized) in the environment, not only in `resource-gate.json`. On clean checkouts without those tools, verify `/proc/meminfo` `MemAvailable` leaves at least 15-25% (minimum 4 GiB) headroom, run builds serially, and bound `-j` / `LEAN_NUM_THREADS` for peak per-worker RAM
