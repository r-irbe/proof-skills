# Goedel-Architect, Kimina & LeanHammer Proving Pipeline

> Protocol for scaling Lean 4 theorem proving from single-tactic loops to
> DAG-parallel blueprint decomposition, header-cached batch verification, and
> premise-aware hammer dispatch. Pair with [`lean4-proof-strategy.md`](./lean4-proof-strategy.md)
> and [`lean4-tactic-hierarchy.md`](./lean4-tactic-hierarchy.md).

---

## 1. Goedel-Architect: Blueprint DAG & Global Refinement (`arXiv:2606.06468`)

Instead of recursive top-down lemma decomposition (which traps provers in local
dead ends), author a single type-checked Lean 4 **blueprint file** representing
an acyclic dependency graph terminating in a unique sink theorem:

1. **Blueprint Skeleton**: State definitions and intermediate helper lemmas with
   explicit dependency placeholders (`:= by sorry_using [dep1, dep2]`).
2. **Compiler Gate**: Type-check the skeleton once before dispatching workers.
3. **Topological Wave Dispatch**: Partition the DAG into parallel waves via
   Kahn's algorithm (`lean_blueprint(action="dag_schedule")` or
   `scripts/lean/blueprint_dag_scheduler.py`). Dispatch every lemma in wave $k$
   concurrently using an **isolated context slice** containing only the file
   header and that lemma's transitive upstream dependencies.
4. **Global Refinement**: If a lemma fails to close, compute its downstream
   blast radius and refine the blueprint graph (strengthen hypotheses, split or
   merge intermediate lemmas) rather than blindly retrying identical tactics.

---

## 2. Kimina Lean Server & Kimina-Prover (`arXiv:2504.21230`, `arXiv:2504.11354`)

### Batch Verification with Header-Keyed LRU Worker Pools
When verifying candidate proofs or parallel DAG waves at scale:

- **Header/Body Split**: Separate each snippet into its canonical import/option
  header $H$ (hashed to a deterministic key) and proof body $B$.
- **LRU Warm Routing**: Route jobs to idle worker processes already warmed with
  matching `headerHash`, avoiding repeated `Mathlib` initialization overhead.
  Only evict the least-recently-used idle worker when all slots hold other
  headers.
- **Bounded Concurrency**: Cap active workers to physical core budget so memory
  pressure never triggers OOM kills or `lake` lock contention.

### Formal Reasoning Pattern (`Kimina-Prover`)
Prefer structured intermediate `have` and `suffices` milestones over long flat
tactic chains. Each `have` step creates an independently verifiable checkpoint
that simplifies repair and auto-slimming.

---

## 3. LeanHammer Premise-Aware Cascade (`arXiv:2506.07477`)

When closing a subgoal, rank local hypotheses by identifier overlap with the
target goal (lightweight LeanPremise local-context adaptation), then execute a
fail-closed cascade gated on available imports:

1. **Presburger / Nat / Int**: `omega` (kernel-fast).
2. **Congruence & E-matching**: `grind [top_local_hyps]`.
3. **LeanHammer** *(only when `Hammer` is imported)*: `hammer [top_local_hyps]`
   (LeanPremise + Aesop/Lean-auto translation -> external ATP -> Duper kernel
   reconstruction).
4. **White-box / Superposition Fallbacks**: `aesop` (when `Aesop`/`Mathlib` is
   imported), `duper [top_local_hyps]` (when `Duper` is imported), and
   `simp_all [top_local_hyps]`.

In core-only lanes (no `Hammer`/`Mathlib`), omit external tactics automatically
so no invalid tactic syntax is emitted.
