---
name: "lean-kernel-optimization"
description: |
  USE FOR: Lean 4 kernel WHNF optimization, @[csimp] twins, BitVec/SWAR packing, ZDDs, and C++/SIMD codegen.
  DO NOT USE FOR: high-level Prop refactoring (@lean-proof-refactor) or basic proving (@lean-proof).
  TRIGGERS: kernel optimization, WHNF, csimp, SWAR, BitVec, ZDD, kernel_decide, instructions:u, lean-project.toml.
tier: hot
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
  - skill:lean-proof
  - skill:lean-proof-refactor
  successors:
  - skill:lean-proof-review
  - skill:lean-verification-gate
metadata:
  version: 0.13.9
  source_spec: KERNEL-LAW-01..48, WAVE-13 G1, Wave-20, GMP/PolyBitOp, W35, Phase-27, Stage-2 LKC02, Hex
  last_reviewed: '2026-12-26'
---

# Lean 4 Kernel WHNF, SWAR & Hardware Codegen (`KERNEL-LAW-01..48`)

Keep `Prop` specs abstract (`<= 1%` cost via `rfl`), while keeping hot `def`s and hardware targets (`PolyBitOp`
MLIR/PTX/AVX2/C++20) monomorphic and unboxed (`WAVE-13 G1`, `-31`).

## Routing
- **USE FOR:** `whnf`/`is_def_eq`, `@Nat.rec`/`Bool.rec`/`cond`, `@[csimp]` twins, SWAR/ZDDs, `twinlit` PMU,
  `proof-total-v1` Spec-floor slimming, `checked-small -> NeedsWide`.
- **DO NOT USE FOR:** general proving (`@lean-proof`), `Prop` refactoring (`@lean-proof-refactor`), lookup tables (`-29`/`-30`).

## Workflow
1. **Static Audit** -- `lean_diagnostics`/`lean_metrics` for `brecOn` (`-06`), `ite` (`-08`), pow2 `/`/`%` (`-14`),
   typeclasses (`-23`), lookup tables (`-30`), Sec. 1/2/3 splits (`-31`).
2. **Sec. 1/2/3 Split** -- `abbrev` specs (Sec. 1), zero-`Prop` `def`s + `nat_lit`s (Sec. 2, `-25B`), `rfl`/`@[csimp]` (Sec. 3).
3. **WHNF & GMP Scaling** -- Pair `Nat.succ`/`Nat.add 1` (`ADR-INV-0025`), `Nat.mul x x` vs wide `Nat.pow x 2`
   (`0.58x`, >=30 limbs), doubled-lane SWAR (`-34`), param `iterLoop2` (`-39`), adaptive GMP SWAR (`-40`), Jacobi
   half-sqr (`-35`), `swar_nocarry_cert` (`-41`), even/odd FFT-cliff split (`-42`), 8x Block-CDQ + crossover
   (`-36`), unpacked `Nat.rec` (`-32`) + 2-step unroll (`-33`), `NatTree` `decide +kernel`, Kronecker-packed GMP dot
   products (`-44`), direct `Nat.rec`/`List.rec` drivers + `@[csimp]`/`@[implemented_by]` twins (`-45`), two-word
   delayed Barrett `(lo, hi)` accumulators (`-46`), `UInt32` packing + hoisted RC-unique `getRow` (`-47`, linear
   `Vector.swap`/`modify`/`map` over `getElem`+`set`), and `Lean.RArray` + raw `Nat.*` + chunked certs +
   `noncomputable` large literals (`-48`). Prefer `Nat.divExact`/`Int.divExact` (`mpz_divexact`) when divisibility
   is proved (stdlib fast path over regular division). Replace `Int.sign`'s constructor-based GMP magnitude copy
   with a `@[csimp]` zero-comparison (`Hex.Int.signImpl`, `Hex.Int.sign_eq_signImpl`), verifying registration via
   `Lean.Compiler.CSimp.ext`. Back up `@[csimp]` replacements with a post-build C-IR gate scanning
   `.lake/build/ir/*.c` (`hex-dev-full/scripts/ci/check_rank_compiler.py`), because source import checks miss silent
   visibility drops that leave slow reference calls in `LEAN_EXPORT` entry points. Under the module system,
   unexposed core `Array`/`Vector` helpers stall `decide`/`rfl`: use `scoped instance (priority := 1100)` or
   `@[expose]` `List`-routed shims (`HexBasic/ArrayDecEq.lean`, `HexBasic/OfFn.lean`) with `@[csimp]` redirects
   back to `_root_.Array.*`/`_root_.Vector.*` (`Subsingleton.elim` for `DecidableEq`; drop at Lean `v4.35.0-rc1`).
   Similarly, when well-founded `List.mergeSort` stalls in `decide +kernel`, wrap an `@[expose]` structural
   `fuel = xs.length` `Hex.List.sort` (`HexBasic/Sort.lean`) and `@[csimp]` back to `_root_.List.mergeSort`.
   Where a range invariant (`ZPoly.Canonical f m`, `0 <= coeff < m`) proves a canonicalization is the identity
   (`hex-dev-full/HexHensel/SPEC/hex-hensel.md`), skip redundant `reduceModPow` (e.g. even-exponent quadratic
   Hensel steps) via `@[csimp]` while keeping proofs on the unchanged reference algorithm.
   For literal-constructed invariant structs (`Hex.Perm n`, `hex-dev-full/HexPermGroup/SPEC/hex-perm-group.md`),
   default proof fields to `:= by decide` so callers write `Perm.mk #v[1, 2, 0]` without boilerplate (`decide`
   avoids root-namespace helper lifting at command scope). Compile checked construction in `O(n)` time/space via
   `@[csimp]` by scattering a candidate inverse and checking both inverse identities, proving equality with the
   spec so rejection (exact length, `< n`, distinct—never modulo-reducing indices) is preserved alongside acceptance.
   For non-scored `@[extern]` runtimes over proof-carrying
   context structs (`MontCtx`), `Prop` fields erase so data fields shift to C indices `0, 1, ...` (`UInt64` byte
   offsets `0, 8`); mark context params `@&` (`b_lean_obj_arg`) to cut RC inc/dec traffic and mirror changes in C.
4. **Proof-Size & 3-Axiom Gate** -- Strip `omega`/`grind`/`match_1_*` to `Spec` floor (`-37`); diff `sub.ndjson` vs
   `spec.ndjson` (`-38`), and cut shared topology closures across all proof files (`-43`). Close via `kernel_decide`
   (`rfl | decide +kernel | omega`), set `profile = "kernel"`, verify `real - twinlit` (`instructions:u`).
5. **Allocation & Profile Capture** -- Ordinary DHAT heap mode misses Lean 4's statically linked `mimalloc` and
   small-object fast path (`lean_alloc_small_object_core`); use `LD_PRELOAD` + `valgrind --tool=dhat --mode=ad-hoc`
   wrapping Lean/mimalloc/GMP allocation entry points with a thread-local `depth` guard, entry/exit `active` callback
   scoping, and a `-DSIGN_DET_CHECK` self-test fixture (`hex-dev-full/scripts/bench/sign_det_allocations.c`,
   `graphiso_dhat.c`). For clean-checkout timed-region profiling (`hex-dev-full/scripts/profile/readiness_capture.py`),
   enforce clean `git status --porcelain`, acquire a CPU lease, record a `(wall_ns_at_spawn, mono_ns_at_spawn)` anchor,
   pair `perf record --clockid mono` with a timed-region sidecar (`LEAN_BENCH_TIMED_REGIONS_SIDECAR`), and commit only
   summaries + a SHA-256 provenance manifest.

## Recovery & STOP
- Revert `let`-sharing (`-01B`), Kronecker blowup, or unrolling regressing full-pipeline `real - twinlit`.
- Never keep `grind`, `native_decide`, `unsafe`, `@[implemented_by]`, or `@[extern]` on scored paths.

## Handoffs
- **Predecessors:** `lean-proof`, `lean-proof-refactor`.
- **Successors:** `lean-proof-review`, `lean-verification-gate`.

## Detailed reference
- Card: [`../../references/cards/lean-kernel-optimization-tables.md`](../../references/cards/lean-kernel-optimization-tables.md)
- Handbook: [`../../references/handbooks/lean-kernel-optimization-handbook.md`](../../references/handbooks/lean-kernel-optimization-handbook.md)
- Templates: [`../../templates/core/Template_KernelWHNF.md`](../../templates/core/Template_KernelWHNF.md),
  [`../../templates/core/Template_ProofCarryingCodegen.md`](../../templates/core/Template_ProofCarryingCodegen.md)

## See also
- [`../lean-asymptotic-algorithms/SKILL.md`](../lean-asymptotic-algorithms/SKILL.md)
- [`../lean-computational-reflection/SKILL.md`](../lean-computational-reflection/SKILL.md)
- [`../lean-egraph-cpsat-superopt/SKILL.md`](../lean-egraph-cpsat-superopt/SKILL.md)
- [`../lean-unboxed-limbs-swar/SKILL.md`](../lean-unboxed-limbs-swar/SKILL.md)
- [`../lean-worker-wrapper-cps/SKILL.md`](../lean-worker-wrapper-cps/SKILL.md)
- [`../lean-proof-refactor/SKILL.md`](../lean-proof-refactor/SKILL.md)
- [`../lean-core-only/SKILL.md`](../lean-core-only/SKILL.md)
