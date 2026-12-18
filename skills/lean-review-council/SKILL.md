---
name: "lean-review-council"
description: |
  USE FOR: orchestrating a 5-member Lean 4 proof review council (Sigma Kernel Guardian, Phi Statement Oracle, Nu Novelty Scout).
  DO NOT USE FOR: reviewing one Lean proof in isolation (@lean-proof-review).
  TRIGGERS: review council, RALPH loop, council vote, SDR, council topology.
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
  - skill:lean-proof-review
  - skill:lean-specification
  - skill:lean-research
  successors:
  - skill:lean-proof-review
  - skill:lean-verification-gate
  - skill:lean-doc-sync
  - skill:lean-retro-methodology
  - skill:research-council
metadata:
  version: 0.6.0
  source_spec: skills/lean-review-council/SKILL.md (this file)
  last_reviewed: '2026-12'
---

# Lean 4 Review Council
A formal 5-seat voting council executing `lean-proof-review` with high reliability.
## Routing
- **USE FOR:** orchestrating a 5-member Lean 4 proof review council with RALPH loops (member/council/project/meta scales),
  SDR voting, topology selection, parallel dispatch with cascading handlers, spec lifecycle, inter-council collab,
  Zettelkasten synthesis, calibration, and enforcement.
- **DO NOT USE FOR:** single-proof review (`@lean-proof-review`), proof writing (`@lean-proof`), or running CI.
## Workflow
1. Identify scope (theorem / file / module / project / meta-council cross-module).
2. Pick topology (handbook Part 4: Star for first pass, Pipeline for sequential deps, Hierarchical for project scale, Hub-Spoke for inter-council).
3. Run Part 12 (Execution Protocol) end-to-end.
4. On blocking findings, enter SDR (handbook Part 3); on approval, dispatch Documenter + Synthesizer for session report
   and Zettelkasten update.
5. Aggregate module/project reports; convene Meta-Council for cross-module coherence when needed.
## Recovery & STOP
- STOP if >2 members vote RED on one artifact -- enter SDR (Part 3) before further dispatch.
- STOP if RALPH loop exceeds 3 iterations without convergence -- escalate to Meta-Council (Part 10) or handoff to
  `@lean-research` to widen evidence.
- STOP if Documenter or Synthesizer fails to produce a session report -- session is incomplete; do not aggregate.
- STOP if Seat `Sigma` has not independently replayed every target theorem under `lean --trust=0` (or `lean4checker --fresh`)
  with a captured `#print axioms` receipt (subset of `{propext, Classical.choice, Quot.sound}`,
  zero `sorryAx`/`Lean.ofReduceBool`/`grind`); author self-reports never satisfy the gate.
- STOP before any RALPH Handle edit/integration if freeze/wave status and `git status` are unchecked -- NEVER revert,
  discard, or overwrite dirty/untracked files; use isolated git worktrees on feature branches.
## Handoffs
- **Predecessors:** `agent:gateway`, `skill:lean-proof-review` (council escalation), `skill:lean-specification`, `skill:lean-research` (evidence widening).
- **Successors:** `skill:lean-proof-review` (re-review), `skill:lean-verification-gate` (CI gates).
## Detailed reference
- **Layer-1 Fast Lookup Card (read first):** [`references/cards/lean-review-council-tables.md`](../../references/cards/lean-review-council-tables.md)
- Full handbook, decision trees, and tables:
  [`references/handbooks/lean-review-council-handbook.md`](../../references/handbooks/lean-review-council-handbook.md).
## See also
- [`../../references/handbooks/lean-review-council-handbook.md`](../../references/handbooks/lean-review-council-handbook.md) --
  Complete `lean-review-council` Handbook
- [`../lean-gateway/SKILL.md`](../lean-gateway/SKILL.md) -- Top-level skill router
