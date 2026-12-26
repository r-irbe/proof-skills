---
name: "lean-kernel-optimization-tables"
description: "Layer-1 fast 3-table lookup card auto-extracted from references/handbooks/lean-kernel-optimization-handbook.md."
generated_from: "references/handbooks/lean-kernel-optimization-handbook.md"
skill_ref: "skills/lean-kernel-optimization/SKILL.md"
---

# `lean-kernel-optimization` -- Fast 3-Table Lookup Card (Layer 1)

> Auto-generated from [`../handbooks/lean-kernel-optimization-handbook.md`](../handbooks/lean-kernel-optimization-handbook.md) by `scripts/lean/compile_handbook_tables.py`.
> Read this compact card first during interactive proving; open the Layer-2 handbook only when deep derivations or annexes are needed.

## 1. Goal-Shape -> Tactic / Template

| Goal / Term Shape | Primary Tactic / Law | Template / Notes |
| :--- | :--- | :--- |
| `let x := e` inside hot `@Nat.rec` step body | `KERNEL-LAW-01`, `KERNEL-LAW-01B`, `ADR-INV-0025` | `kernel-friendly-term-design` |
| Sibling calls `(f x, g (f x))` or `Nat.add (f x) (f x)` | `KERNEL-LAW-01C` | `kernel-friendly-term-design` |
| Closed expression `(1 <<< 64) - 1` or table inside lambda | `KERNEL-LAW-02`, `KERNEL-LAW-11` | `closed-def-whnf-caching` |
| Deeply curried `fun a b c d => ...` or `k + 1` step increment | `KERNEL-LAW-02B`, `KERNEL-LAW-03`, `KERNEL-LAW-03B` | `kernel-friendly-term-design` |
| `termination_by` / `brecOn` or `if h : c then ... else ...` | `KERNEL-LAW-06`, `KERNEL-LAW-07`, `KERNEL-LAW-08` | `kernel-friendly-term-design` |
| Nested tuple state `(a, (b, (c, d)))` or wide CPS arity | `KERNEL-LAW-09`, `KERNEL-LAW-10`, `KERNEL-LAW-24` | `kernel-friendly-term-design` |
| Signed recurrence `a - b` or modular polynomial GCD | `KERNEL-LAW-12`, `KERNEL-LAW-12B` | `kernel-friendly-term-design` |
| `x * x` on multi-limb (`>= 32` limbs) vs single-limb `Nat` | `KERNEL-LAW-13`, `KERNEL-LAW-13B` | `gmp-swar-word-packing` |
| `n / 2^k`, `n % 2^k`, or base-`B` Horner digit packing | `KERNEL-LAW-14`, `KERNEL-LAW-14B`, `KERNEL-LAW-14C` | `gmp-swar-word-packing` |
| Fixed-width array/DP recurrence or bitboard transition | `KERNEL-LAW-15`, `KERNEL-LAW-16`, `KERNEL-LAW-20` | `gmp-swar-word-packing` |
| Finite-state graph/polyomino/automaton frontier search | `KERNEL-LAW-17`, `KERNEL-LAW-18`, `KERNEL-LAW-18B` | `algorithm-class-substitution` |
| Branching search with lookahead constraints & symmetry | `KERNEL-LAW-19`, `KERNEL-LAW-19B`, `KERNEL-LAW-21` | `algorithm-class-substitution` |
| Parametric hot `def step (cfg : Config)` vs concrete loop | `KERNEL-LAW-22..25B`, `WAVE-13 G1`, `KERNEL-LAW-31` | `abstraction-concrete-duality` |
| Hardware codegen from verified Lean bit/word kernel | `PolyBitOp`, Exact-vs-Packed Lowering | `proof-carrying-codegen` |
| Dense Kronecker packing of wide polynomial/grid states | `KERNEL-LAW-29`, `KERNEL-LAW-29B`, `KERNEL-LAW-30` | `algorithm-class-substitution` |
| Discovery automation (`grind`/EqSat) targeting strict `no-grind` | `KERNEL-LAW-31` Discovery-vs-Submission Boundary | `constructive-decidable-reduction` |
| `List.cons`/`List.rec` repacking across `@Nat.rec` continuations | `KERNEL-LAW-32` (W35-A) | `kernel-friendly-term-design` |
| `let`-binding inside 2-step unrolled `@Nat.rec` step body | `KERNEL-LAW-33` (W35-B) | `kernel-friendly-term-design` |
| Large finite-state / transfer-matrix `decide +kernel` (> 10^5 states/entries) | Phase-27 `r1`-Block-Skip + 3-Layer Sharded GMP-Native Pattern | `algorithm-class-substitution` |
| Kernel dot product of bounded `Nat`/`Int` row & column lists | `KERNEL-LAW-44` (Kronecker-packed GMP dot) | `gmp-swar-word-packing` (`HexMatrix.Packed`) |
| `List.brecOn` / `Nat.brecOn` / `List.range` in kernel loop | `KERNEL-LAW-45` (direct `Nat.rec`/`List.rec` + twins) | `kernel-friendly-term-design` (`HexBasic.Kernel`) |
| Modular dot product over `p < 2^31` / `p < 2^32` | `KERNEL-LAW-46` (two-word delayed Barrett) | `gmp-swar-word-packing` (`HexArith.Barrett.Accumulator`) |
| Small-modulus (`p < 2^31`) matrix elimination buffer | `KERNEL-LAW-47` (`UInt32` + hoisted `getRow`) | `kernel-friendly-term-design` (`HexBerlekamp.PackedKernel`) |
| Large kernel certificate replay (`>= 100` degree) or `>= 256`-elem `List Nat` literal | `KERNEL-LAW-48` (`Lean.RArray` + raw `Nat.*` + chunked certs) | `algorithm-class-substitution` (`Lean.RArray` + raw `Nat.*`) |
| Hot `@[extern]` reading a `structure` with `Prop` invariant fields (non-scored runtime) | Proof-erasure FFI ABI + `@&` borrow (`HexArith.Montgomery.Redc`) | `proof-carrying-codegen` |
| `Int.sign` on multiprecision `Int` in compiled Lean code | `@[csimp]` zero-comparison (`Hex.Int.signImpl`, `Hex.Int.sign_eq_signImpl`) | `abstraction-concrete-duality` (`HexRealRoots.Sign`) |
| Compiled entry point relying on `@[csimp]` replacement | C-IR `@[csimp]` Verification Gate (`hex-dev-full/scripts/ci/check_rank_compiler.py`) | `abstraction-concrete-duality` (`HexRank.Produce`, `HexRank.Polynomial`) |
| `decide`/`rfl` stalled on `Array`/`Vector` (`DecidableEq`, `ofFn`, `map`, `zipWith`) across module boundary | Scoped `List` kernel shim + `@[csimp]` back-redirect (`HexBasic/ArrayDecEq.lean`, `HexBasic/OfFn.lean`) | `abstraction-concrete-duality` (`namespace Hex`, `open scoped Hex`) |

## 2. Intent -> Recipe Phrasebook

| Intent | Recommended Pattern / Tool | Recipe |
| :--- | :--- | :--- |
| "Speed up `rfl` / `decide +kernel` on a recursive function" | `KERNEL-LAW-06`, `KERNEL-LAW-02`, `KERNEL-LAW-23` | Replace `WellFounded.fix` with direct `@Nat.rec`; hoist closed constants outside step lambdas; replace polymorphic `+`/`*` with `Nat.add`/`Nat.mul` |
| "Abstract repeated proof logic without slowing down the kernel" | `WAVE-13 G1`, `KERNEL-LAW-07`, `KERNEL-LAW-22B` | Keep hot `def` specialized to raw unboxed `Nat` + inline `nat_lit`s; state a parametric proof theorem over abstract step parameters and discharge the concrete instance by `rfl` |
| "Choose `Nat.succ k` vs `Nat.add 1 k` in a tight loop" | `ADR-INV-0025`, `KERNEL-LAW-03` | Use `Nat.succ k` when `k` is consumed by a structural `@Nat.rec` eliminator (`Expr::App(Const("Nat.succ"), k)` directly matches the `succ` arm); use `Nat.add 1 q` for arithmetic counters evaluated to `nat_lit` |
| "Eliminate `Classical.choice` and `Lean.ofReduceBool` from a proof" | `KERNEL-LAW-08`, `KERNEL-LAW-22`, `kernel_decide` | Replace `if`/`split` with `@Bool.rec`/`cond`; close concrete goals with 3-rung `kernel_decide` (`first |
| "Implement branch-free low-bit cut/mask on `Nat` words" | `KERNEL-LAW-14`, Nov 11-12 Cut/Mask Contract | Exploit truncating `Nat.sub`: when `k <= s`, `k - s = 0` yields `1 <<< 0 - 1 = 0` mask automatically; guard multi-limb shifts with `Nat.ble a (1 <<< (k - s) - 1)` skip-to-plain-shift when profitable |
| "Lower a Lean SWAR/BitVec kernel to C++20, Rust SIMD, or CUDA PTX" | `PolyBitOp`, Exact-vs-Packed Lowering | Prove equivalence to spec in Lean (`Template_ProofCarryingCodegen.lean`), lower pure bitwise kernels via `PolyBitOp`, and guard multi-limb arithmetic with `checked-small -> NeedsWide` + operand snapshotting |
| "Stream verified state transitions over zero-copy IPC / NVMe" | `alignas(128)` SPSC, `.leangrph`, `io_uring` | Separate cache lines to `128 B` (Zen 3 L2 streamer prefetch pair), align `.leangrph` CSR headers to `128 B` (`64 B` magic/counts + `64 B` SHA-256), and register `2 MB` `HugeTLB` buffers with `io_uring` |
| "Square a wide `Nat` (>= 30 limbs) vs an unboxed `< 2^63` scalar" | `KERNEL-LAW-13`, `KERNEL-LAW-13B`, `KERNEL-LAW-30` | Above ~30 GMP limbs use `Nat.pow x 2` (`0.58x` cost via `mpz_pow_ui -> mpn_sqr`) or shared `Nat.mul`; for single-limb `< 2^63` scalars use direct `Nat.mul x x`; exploit linear `O(L)` single-limb x multi-limb scaling vs `O(L^2)` multi-limb products |
| "Harden a strict `no-grind` 3-axiom submission after e-graph discovery" | `KERNEL-LAW-29`, `KERNEL-LAW-30`, `KERNEL-LAW-31` | Enforce Section 1/2/3 split (`KERNEL-LAW-31`), purge lookup tables/band cutoffs (`KERNEL-LAW-29`/`30`), and replace discovery `grind`/`eqsat` traces with direct `kernel_decide` / `rw` proofs |
| "Collapse a kernel list dot product to 1 GMP multiply (4 for signed)" | `KERNEL-LAW-44` (`HexMatrix.Packed`, `HexBareiss.Kernel`) | Pack row as `sum a_k * 2^(W*k)` (`packRow`), reverse-pack column (`packCol`), extract slot `r - 1` via `Nat.mul` + `Nat.shiftRight` + `Nat.land`, guarded by `r * k^2 < 2^W` (`allAbsLt` for `(pos, neg)` split) |
| "Avoid `brecOn` `below` tuples while keeping compiled speed" | `KERNEL-LAW-45` (`HexBasic.Kernel`, `HexMatrix.Packed.dotNat`) | Write raw `Nat.add`/`Nat.land`/`Nat.beq`/`cond`, `Nat.rec` `iterUp`/`fuelRec`, and `noncomputable List.rec` paired with `@[csimp]`/`@[implemented_by]` compiled twins + `scoped simp` proof restoration |
| "Delay modular reduction inside a `UInt64` dot-product loop" | `KERNEL-LAW-46` (`HexArith.Barrett.Accumulator`, `HexBerlekamp.DelayedKernel`) | Use full-range `< 2^64` `barrettReduce`, pass unboxed `(lo, hi)` scalars with inline carry `hi + (if lo + q < lo then 1 else 0)`, and drop the window counter when `m < barrettWindow` (`2^12`) |
| "Avoid boxed residues and matrix copies in small-modulus elimination" | `KERNEL-LAW-47` (`HexBerlekamp.PackedKernel`) | Store `p < 2^31` entries in tagged-immediate `UInt32` (`lean_box_uint32`), hoist `Matrix.getRow` once per column so `modifyEntries` mutates in place at `RC = 1`, and bridge via `@[csimp]` |
| "Scale kernel replay of permutation/certificate checks without blowing RAM or recursion depth" | `KERNEL-LAW-48` (`Lean.RArray` + raw `Nat.*` + chunking) | Pack state into `Nat`, index via `Lean.RArray` with raw `Nat.*` (never `&&&`/`>>>` operators!), split checks into ~256-item declarations, and place `>= 256`-elem `List Nat` literals in `noncomputable def` |
| "Eliminate RC churn and read erased `MontCtx`-style structs from C `@[extern]`" | Proof-erasure FFI ABI + `@&` borrow (`HexArith.Montgomery.Redc`, non-scored runtime) | Drop `Prop` fields mentally when indexing C ctor slots (`0, 1, ...`; `lean_ctor_get_uint64` byte offsets `0, 8` for `UInt64`), mark hot context params `@&` (`b_lean_obj_arg`), and cross-check native vs Lean body |
| "Avoid GMP magnitude copying in compiled `Int.sign`" | `@[csimp]` zero-comparison (`HexRealRoots.Sign`) | Define `@[expose] def Hex.Int.signImpl (z : Int) := if z < 0 then -1 else if z = 0 then 0 else 1` and register `@[csimp] theorem Hex.Int.sign_eq_signImpl : @Int.sign = @signImpl`; verify `Lean.Compiler.CSimp.ext` and boundary `#guard`s |
| "Prove a `@[csimp]` replacement actually fires in compiled entry points" | C-IR `@[csimp]` Verification Gate (`hex-dev-full/scripts/ci/check_rank_compiler.py`) | After `lake build`, scan `.lake/build/ir/*.c` for `LEAN_EXPORT` caller bodies; assert zero reference calls (`rowReduceWith`, `lowerCheck`, `dot`) and expected `*Impl` call counts (`len(calls) >= 3`, `calls == ['Impl']`) |
| "Unblock `decide`/`rfl` on `Array`/`Vector` under the module system without slowing compiled code" | Scoped `List` kernel shim + `@[csimp]` back-redirect (`HexBasic/ArrayDecEq.lean`, `HexBasic/OfFn.lean`) | Route `scoped instance (priority := 1100)` (`instDecidableEqArray`/`Vector`) and `@[expose]` shims (`ofFn'`, `map'`, `zipWith'`) through `List.*` for kernel reduction, then `@[csimp]` back to `_root_.Array.*`/`_root_.Vector.*` (`Subsingleton.elim` for `DecidableEq`); drop at Lean `v4.35.0-rc1` |

## 3. Error / Bottleneck -> Fix

| Error / Bottleneck | Root Cause | Remediating Fix |
| :--- | :--- | :--- |
| `(deterministic) timeout at whnf, maximum number of heartbeats` | Unfolding `WellFounded.fix`/`brecOn`, parametric typeclass dictionaries in hot step (`WAVE-13 G1`), or unshared sibling WHNF trees | `KERNEL-LAW-06` (`@Nat.rec`), `KERNEL-LAW-23` (primitive `Nat.*` constants), `WAVE-13 G1` (monomorphize hot `def`) |
| `code generator does not support recursor 'Nat.rec' / 'Bool.rec'` | Raw `@Nat.rec` / `@Bool.rec` is fast in kernel WHNF (`rfl`), but Lean 4's LCNF native compiler requires structural `match` / `cond` | Use `@Nat.rec`/`@Bool.rec` only in kernel-evaluated `rfl` lanes, OR pair with a computable `@[csimp]` twin using `cond` + structural pattern matching (`KERNEL-LAW-07`, `KERNEL-LAW-08`) |
| Microbenchmark win (`-5%`) turns into full-file regression (`+3%`) | `ADR-INV-0025` Single-Consumer Isolation Paradox: microbench evaluated result directly to WHNF without realistic downstream consumer | Always benchmark inside the real consumer pipeline using `real - twinlit` PMU **sum-of-per-slot-medians-of-three** (`instructions:u`) |
| Wrong answer `0` when isolating lowest set bit with `x &&& (0 - x)` | Truncating `Nat` subtraction evaluates `0 - x = 0` for all `x : Nat`! Two's-complement `-x` only holds on `BitVec w` / `UInt64` | Never write `0 - x` on `Nat`! On `BitVec w` use `x &&& (-x)`; on `Nat` clear lowest bit via `x &&& (x - 1)` (for `x > 0`) or compute 1-bit shift overlap `x &&& (x >>> 1)` (`KERNEL-LAW-18B`) |
| `depends on axiom Lean.ofReduceBool` / `Lean.trustCompiler` | Proof invoked `native_decide`, `decide +native`, or `bv_decide` on a strict 3-axiom target | Switch to 3-rung `kernel_decide` (`first |
| Native Rust/C++ port silently overflows or corrupts aliased buffer | Arbitrary-precision Lean `Nat`/`Int` lowered to fixed `u64`/`i64` without width guard, or in-place `out == lhs` clobbered before read | Enforce `checked-small -> NeedsWide` fallback to `GMP`/`rug`, snapshot aliased inputs before mutation, and run `#eval` vs native conformance vectors `N01..N12` |
| Kronecker polynomial packing regresses kernel time (`polydisc`) | Packing degrees into one huge `> 100`-limb `Nat` induces `O(L^2)` GMP multiplication overhead | Apply `KERNEL-LAW-29B` / `KERNEL-LAW-30`: keep coefficients in bounded limb tuples or subresultant PRS rather than monolithic Kronecker `Nat`s |
| Wide squaring misses `0.58x` GMP speedup or scalar `x ^ 2` regresses | Wrong choice between `Nat.pow x 2` and `Nat.mul x x` across limb regimes | Use `Nat.mul x x` on `< 2^63` scalars (`KERNEL-LAW-13B`) and `Nat.pow x 2` (`mpn_sqr`, `0.58x`) on wide `>= 30`-limb `Nat`s (`KERNEL-LAW-13`/`30`) |
| Kernel list dot product builds `below` tuples on every cons step | Structural equation compiler elaborates through `List.brecOn`/`Nat.brecOn` | Use `noncomputable List.rec` (`dotNat`) or `Nat.rec` (`iterUp`/`fuelRec`) paired with `@[csimp]`/`@[implemented_by]` compiled twins (`KERNEL-LAW-45`) |
| Delayed Barrett loop allocates tuple boxes or calls `UInt64.addCarry` extern | Accumulator passed as `UInt64 x UInt64` or via helper extern | Unbox `(lo, hi)` scalar arguments, inline carry `hi + (if lo + q < lo then 1 else 0)`, and use count-free `delayedDotRun` when `m < barrettWindow` (`KERNEL-LAW-46`) |
| `Matrix.modifyEntries` copies whole matrix on every row addition | Source row borrow keeps backing buffer refcount `> 1` | Hoist freshly materialized `Matrix.getRow A src` once per column/pivot so `rowAddFrom` mutates in place at `RC = 1`; prefer `Vector.swap`/`Vector.modify`/`Vector.map` over `getElem`+`set` (`KERNEL-LAW-47`) |
| `Lean.RArray` lookup is slower than `List` in kernel replay (e.g., `HS` `53.7s` vs `30.9s`) | Combining `Lean.RArray` with operator spellings (`&&&`, `>>>`, ` |  |
| `maximum recursion depth` compiling large `List Nat` literal (`>= 256` elems) or monolithic replay OOM/timeout | Native codegen recurses on long list literals; single-declaration certs retain all intermediate WHNF work (`Co3` timeout `107s / 19.8 GB`) | Wrap large `List Nat` literals in `noncomputable def` and chunk certs into ~256-item declarations (`Co3` `114s` total, `8.6s` max decl, `5.0 GB` peak; `KERNEL-LAW-48`) |
| C `@[extern]` reads garbage field or pays RC inc/dec per call on proof-carrying context struct | C assumed `Prop` fields occupy ctor slots, or omitted `@&` so caller transfers ownership (`lean_obj_arg`) | Index only surviving data fields (`0, 1, ...`; `UInt64` byte offsets `0, 8` via `lean_ctor_get_uint64`), annotate context param `@&` (`b_lean_obj_arg`), and mirror any field reorder in C + native cross-checks (`HexArith.Montgomery.Redc`) |
| Compiled `Int.sign` allocates/copies positive multiprecision GMP magnitudes (or `@[csimp]` silently absent) | Constructor-based `Int.sign` converts magnitude to `Nat`; value `#guard` alone cannot detect missing compiler rewrite | Register `@[csimp] theorem Hex.Int.sign_eq_signImpl : @Int.sign = @signImpl` (`if z < 0 then -1 else if z = 0 then 0 else 1`, axioms `[propext, Quot.sound]`); assert `Lean.Compiler.CSimp.ext` mapping in `run_cmd` |
| Umbrella imports `@[csimp]` impl module, yet compiled bench stays slow | Silent compiler-replacement visibility drop leaves reference calls (`rowReduceWith`, `lowerCheck`, `dot`) in generated C; source import checks cannot see codegen | Run a post-build C-IR `@[csimp]` Verification Gate (`hex-dev-full/scripts/ci/check_rank_compiler.py`) over `.lake/build/ir/*.c`, asserting `ref_calls == 0` and expected `*Impl` call counts in `LEAN_EXPORT` caller bodies |
| `decide`/`rfl` gets stuck on `Array`/`Vector` equality, `ofFn`, `map`, or `zipWith` across a module boundary | Exposed core wrappers delegate to unexposed auxiliaries (`Array.instDecidableEqImpl`, derived `decEq`, `ofFn.go`, `map` loop, `zipWithMAux`) whose bodies are unavailable downstream | Add `scoped instance (priority := 1100)` / `@[expose]` `List`-routed shims inside `namespace Hex` (`HexBasic/ArrayDecEq.lean`, `HexBasic/OfFn.lean`) with `@[csimp]` back-redirects to `_root_.Array.*`/`_root_.Vector.*` (`Subsingleton.elim` for `DecidableEq`); remove when toolchain reaches Lean `v4.35.0-rc1` |
