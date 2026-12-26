---
name: lean-kernel-optimization-handbook
description: Reference handbook for @lean-kernel-optimization.
extracted_from: skills/lean-kernel-optimization/SKILL.md
---

# Lean 4 Kernel WHNF, ZDD, SWAR, and Proof-Carrying Hardware Codegen Handbook (`KERNEL-LAW-01..48`)

> **Scope**: Public reference manual for Lean 4 kernel reduction cost (`type_checker.cpp` WHNF, `m_st->m_whnf` caching, `@Nat.rec` / `@Bool.rec` dispatch, GMP `mpz` big-integer arithmetic, SWAR word packing, ZDD state compression), the `WAVE-13 G1` Abstraction-Concrete Duality Cost Law, `ADR-INV-0025` step-index vs fuel mechanics, and Proof-Carrying Hardware Lowering (`PolyBitOp` MLIR/PTX/AVX2/C++20, exact vs packed arithmetic boundaries, and 128B wait-free SPSC / `.leangrph` `mmap` / `io_uring` substrates).
> **Encoding**: Scoped Unicode policy (`typographic-free` by default) per `INV-001`.

---

## 1. Quick-Lookup Indexing Tables (`mathcomp-skills` Three-Entry-Point Pattern)

### Table 1: Goal-Shape-First (`templates` Entry Point)

| Goal / Term Shape | Primary Kernel Law(s) | Recommended AltProof Route | Canonical Kernel Pattern / Tactic |
| :--- | :--- | :--- | :--- |
| `let x := e` inside hot `@Nat.rec` step body | `KERNEL-LAW-01`, `KERNEL-LAW-01B`, `ADR-INV-0025` | `kernel-friendly-term-design` | Inline single-use `let` bindings (`Expr::Let` + zeta tax); bind `let x := e` only when `>= 2` uses are dynamically evaluated on the active path AND confirmed by `real - twinlit` PMU |
| Sibling calls `(f x, g (f x))` or `Nat.add (f x) (f x)` | `KERNEL-LAW-01C` | `kernel-friendly-term-design` | Lean's WHNF cache is NOT shared across sibling `Expr` nodes; hoist `let fx := f x` once when `f` is non-trivial |
| Closed expression `(1 <<< 64) - 1` or table inside lambda | `KERNEL-LAW-02`, `KERNEL-LAW-11` | `closed-def-whnf-caching` | Hoist to a top-level closed `def` (memoized in `m_st->m_whnf`) or pre-evaluate at elaboration time via `eval_nat%` |
| Deeply curried `fun a b c d => ...` or `k + 1` step increment | `KERNEL-LAW-02B`, `KERNEL-LAW-03`, `KERNEL-LAW-03B` | `kernel-friendly-term-design` | Place invariant binders outermost; prefer `Nat.succ k` on `@Nat.rec` step accumulators and `Nat.add 1 q` (constant on LHS) on non-structural counters (`ADR-INV-0025`) |
| `termination_by` / `brecOn` or `if h : c then ... else ...` | `KERNEL-LAW-06`, `KERNEL-LAW-07`, `KERNEL-LAW-08` | `kernel-friendly-term-design` | Replace `WellFounded.fix`/`brecOn` with direct `@Nat.rec`; replace `ite`/`dite` (`Decidable` synthesis) with `@Bool.rec` or `cond` (`cond` also compiles in LCNF) |
| Nested tuple state `(a, (b, (c, d)))` or wide CPS arity | `KERNEL-LAW-09`, `KERNEL-LAW-10`, `KERNEL-LAW-24` | `kernel-friendly-term-design` | Flatten into unboxed CPS (`<= 6` scalar registers) or SWAR width-2 word pairs (`KERNEL-LAW-24`: width-2 + 1-bit step beats width-1, width-3, and width-4) |
| Signed recurrence `a - b` or modular polynomial GCD | `KERNEL-LAW-12`, `KERNEL-LAW-12B` | `kernel-friendly-term-design` | Avoid `Int`/`Rat`/`ZMod` boxing in hot kernels; use direct `@Nat.rec` sign-magnitude or unnormalized `(pos, neg)` `Nat` pairs |
| `x * x` on multi-limb (`>= 32` limbs) vs single-limb `Nat` | `KERNEL-LAW-13`, `KERNEL-LAW-13B` | `gmp-swar-word-packing` | `mpz_mul(r, a, a)` triggers `mpn_sqr` above `SQR_TOOM2_THRESHOLD` (~30 limbs), saving `-14%..-21%` in own window (`NR-076`); below ~20 limbs `let`-sharing overhead dominates |
| `n / 2^k`, `n % 2^k`, or base-`B` Horner digit packing | `KERNEL-LAW-14`, `KERNEL-LAW-14B`, `KERNEL-LAW-14C` | `gmp-swar-word-packing` | Replace `/ 2^k` and `% 2^k` with `Nat.shiftRight` and `Nat.land`; aggregate Horner digits in balanced binary chunks aligned to 64-bit GMP limbs (`KERNEL-LAW-16B`) |
| Fixed-width array/DP recurrence or bitboard transition | `KERNEL-LAW-15`, `KERNEL-LAW-16`, `KERNEL-LAW-20` | `gmp-swar-word-packing` | Pack `k` lanes into one GMP `Nat` word (Kronecker SWAR); unroll fixed-trip kernels via binary-doubling combinators (`t0..t6`); evaluate cellular/crypto rules in ANF (`^^^`, `&&&`, `|||`) |
| Finite-state graph/polyomino/automaton frontier search | `KERNEL-LAW-17`, `KERNEL-LAW-18`, `KERNEL-LAW-18B` | `algorithm-class-substitution` | Canonicalize states as CBV `Nat` words (never tree-recurse over lists); compress frontiers as ZDD/bitmasks; count/test 1-bit shift overlaps (`overlap := w &&& (w >>> 1)`) without `Nat` underflow |
| Branching search with lookahead constraints & symmetry | `KERNEL-LAW-19`, `KERNEL-LAW-19B`, `KERNEL-LAW-21` | `algorithm-class-substitution` | Fuse lookahead checks into one bitwise mask guard; short-circuit `Nat.beq avail 0` immediately; prove finite symmetry/heuristic reorderings via decoupled `List.Perm` certificates |
| Parametric hot `def step (cfg : Config)` vs concrete loop | `KERNEL-LAW-22..25B`, `WAVE-13 G1`, `KERNEL-LAW-31` | `abstraction-concrete-duality` | Specialize hot `def`s to raw unboxed `Nat` literals (`1,600x..3,345x` penalty for parametric hot steps!); isolate Section 1 (Spec), Section 2 (Impl), Section 3 (Bridge via `rfl`) |
| Hardware codegen from verified Lean bit/word kernel | `PolyBitOp`, Exact-vs-Packed Lowering | `proof-carrying-codegen` | Emit MLIR (`ctpop`/`gpu.shuffle xor`), Ada `sm_89` PTX, AVX2/AVX-512 Rust, or freestanding C++20; enforce `exact` (`GMP`/`rug`) vs `checked-small -> NeedsWide` overflow traps (`N01..N12`) |
| Dense Kronecker packing of wide polynomial/grid states | `KERNEL-LAW-29`, `KERNEL-LAW-29B`, `KERNEL-LAW-30` | `algorithm-class-substitution` | Avoid artificial contest cutoffs (`KERNEL-LAW-29`) and static lookup tables (`KERNEL-LAW-30`); refute multi-hundred-limb Kronecker huge-`Nat` blowup (`polydisc`) with bounded subresultant/modular limb regimes |
| Discovery automation (`grind`/EqSat) targeting strict `no-grind` | `KERNEL-LAW-31` Discovery-vs-Submission Boundary | `constructive-decidable-reduction` | Discover rewrites via `grind`/`egg`/CP-SAT off-path; materialize explicit 3-axiom proofs (`kernel_decide`) with zero `grind` residue on submission paths |
| `List.cons`/`List.rec` repacking across `@Nat.rec` continuations | `KERNEL-LAW-32` (W35-A) | `kernel-friendly-term-design` | Pass scalar/limb state directly as unpacked continuation arguments (`prsStepUnpacked`, unpacked base-4 Takahashi) instead of consing/destructuring lists per step |
| `let`-binding inside 2-step unrolled `@Nat.rec` step body | `KERNEL-LAW-33` (W35-B) | `kernel-friendly-term-design` | Eliminate inner `let` bindings in 2-step unrolled `@Nat.rec` bodies via direct helper application (`polyLoop2NoLet`, `loopWin2`, `sieveLoop2`) |
| Large finite-state / transfer-matrix `decide +kernel` (> 10^5 states/entries) | Phase-27 `r1`-Block-Skip + 3-Layer Sharded GMP-Native Pattern | `algorithm-class-substitution` | Split `NatTree` data shards, use 100% GMP-native `Nat` `div`/`mod` (zero `Nat.bitwise`) with `O(1)` `r1`-block skip (`rowWTree`/`blockStartTree` + `checkAllBlocks_ok`), and dispatch `decide +kernel` over balanced binary shard trees under default heartbeats |
| Kernel dot product of bounded `Nat`/`Int` row & column lists | `KERNEL-LAW-44` (Kronecker-packed GMP dot) | `gmp-swar-word-packing` (`HexMatrix.Packed`) | Pack length-`r` row as `sum a_k * 2^(W*k)` (`packRow`), reverse-pack column (`packCol`), extract slot `r - 1` via 1 `Nat.mul` + `Nat.shiftRight` + `Nat.land` (4 products for signed `(pos, neg)` split), guarded by `r * k^2 < 2^W` (`allAbsLt`) |
| `List.brecOn` / `Nat.brecOn` / `List.range` in kernel loop | `KERNEL-LAW-45` (direct `Nat.rec`/`List.rec` + twins) | `kernel-friendly-term-design` (`HexBasic.Kernel`) | Spell ops as raw `Nat.add`/`Nat.land`/`Nat.beq`/`cond`, drive loops with `Nat.rec` (`iterUp`/`fuelRec`) and `noncomputable List.rec` (`dotNat`) paired with `@[csimp]`/`@[implemented_by]` compiled twins + `scoped simp` proof restoration |
| Modular dot product over `p < 2^31` / `p < 2^32` | `KERNEL-LAW-46` (two-word delayed Barrett) | `gmp-swar-word-packing` (`HexArith.Barrett.Accumulator`) | Use full-range `< 2^64` `barrettReduce`, unboxed scalar `(lo, hi)` accumulator args, branchless carry `hi + (if lo + q < lo then 1 else 0)`, and count-free `delayedDotRun` when `m < barrettWindow` (`2^12`) |
| Small-modulus (`p < 2^31`) matrix elimination buffer | `KERNEL-LAW-47` (`UInt32` + hoisted `getRow`) | `kernel-friendly-term-design` (`HexBerlekamp.PackedKernel`) | Store entries as tagged-immediate `UInt32` (`lean_box_uint32`), hoist `Matrix.getRow` once per column so `modifyEntries` mutates in place at `RC = 1`, and bridge via `@[csimp]` |
| Large kernel certificate replay (`>= 100` degree) or `>= 256`-elem `List Nat` literal | `KERNEL-LAW-48` (`Lean.RArray` + raw `Nat.*` + chunked certs) | `algorithm-class-substitution` (`Lean.RArray` + raw `Nat.*`) | Pack state into `Nat`, index via `Lean.RArray` with raw `Nat.*` (never `&&&`/`>>>` operators), chunk checks into ~256-item declarations, and place `>= 256`-elem `List Nat` literals in `noncomputable def` |
| Hot `@[extern]` reading a `structure` with `Prop` invariant fields (non-scored runtime) | Proof-erasure FFI ABI + `@&` borrow (`HexArith.Montgomery.Redc`) | `proof-carrying-codegen` | Access only erased-order data fields (`0, 1, ...`; `UInt64` offsets `0, 8, ...` via `lean_ctor_get_uint64`), mark context params `@&` (`b_lean_obj_arg`) to skip RC inc/dec, and mirror field changes in C + cross-checks |
| `Int.sign` on multiprecision `Int` in compiled Lean code | `@[csimp]` zero-comparison (`Hex.Int.signImpl`, `Hex.Int.sign_eq_signImpl`) | `abstraction-concrete-duality` (`HexRealRoots.Sign`) | Replace constructor-based `Int.sign` magnitude copy with `if z < 0 then -1 else if z = 0 then 0 else 1` via `@[csimp]`; verify mapping in `Lean.Compiler.CSimp.ext` |
| Compiled entry point relying on `@[csimp]` replacement | C-IR `@[csimp]` Verification Gate (`hex-dev-full/scripts/ci/check_rank_compiler.py`) | `abstraction-concrete-duality` (`HexRank.Produce`, `HexRank.Polynomial`) | After `lake build`, scan `.lake/build/ir/*.c` inside `LEAN_EXPORT` caller bodies to verify `ref_calls == 0` and `impl_calls >= min_impl_calls` |
| `decide`/`rfl` stalled on `Array`/`Vector` (`DecidableEq`, `ofFn`, `map`, `zipWith`) across module boundary | Scoped `List` kernel shim + `@[csimp]` back-redirect (`HexBasic/ArrayDecEq.lean`, `HexBasic/OfFn.lean`) | `abstraction-concrete-duality` (`namespace Hex`, `open scoped Hex`) | Define `scoped instance (priority := 1100)` or `@[expose]` shims routed through exposed `List.*`, then `@[csimp]` back to `_root_.Array.*`/`_root_.Vector.*` (`Subsingleton.elim` for `DecidableEq`; remove at Lean `v4.35.0-rc1`) |
| `decide +kernel` stalled on well-founded `List.mergeSort` | Fuel-bounded structural sort + `@[csimp]` back-redirect (`hex-dev-full/HexBasic/Sort.lean`) | `abstraction-concrete-duality` (`Hex.List.sort`) | Define `@[expose]` structural `sort.go` with `fuel = xs.length` and `Hex.List.merge`, prove `sort_eq`, and `@[csimp] theorem sort_eq_mergeSort : @sort = @List.mergeSort` to retain core compiled speed |
| Redundant `reduceModPow` after modular/Hensel step whose output already lies in `[0, m)` | Range-invariant canonicalization removal (`ZPoly.Canonical f m`, `hex-dev-full/HexHensel/SPEC/hex-hensel.md`) | `abstraction-concrete-duality` (`@[csimp]`) | Prove `0 <= coeff < m` (e.g. even-`k` quadratic Hensel squares `m = p^(k/2)` to exact `p^k`, odd `k` overshoots to `p^(k+1)`), then drop `reduceModPow` in a `@[csimp]` twin keeping proofs on the unchanged spec |
| Literal-constructed invariant struct (`Hex.Perm n`) with checked `O(n)` builder | `by decide` defaults + `O(n)` scatter-inverse `@[csimp]` (`hex-dev-full/HexPermGroup/SPEC/hex-perm-group.md`) | `abstraction-concrete-duality` (`Hex.Perm.mk`) | Default proof fields to `:= by decide` (`Perm.mk #v[1, 2, 0]`); scatter candidate inverse and verify both inverse identities in `O(n)` via `@[csimp]`, proving exact match on both accept and reject (no `% n` coercion) |

---

### Table 2: Intent-First (`phrasebook` Entry Point)

| User / Engineer Intent | Target Kernel Law(s) | Actionable Transformation Recipe |
| :--- | :--- | :--- |
| "Speed up `rfl` / `decide +kernel` on a recursive function" | `KERNEL-LAW-06`, `KERNEL-LAW-02`, `KERNEL-LAW-23` | Replace `WellFounded.fix` with direct `@Nat.rec`; hoist closed constants outside step lambdas; replace polymorphic `+`/`*` with `Nat.add`/`Nat.mul` |
| "Abstract repeated proof logic without slowing down the kernel" | `WAVE-13 G1`, `KERNEL-LAW-07`, `KERNEL-LAW-22B` | Keep hot `def` specialized to raw unboxed `Nat` + inline `nat_lit`s; state a parametric proof theorem over abstract step parameters and discharge the concrete instance by `rfl` |
| "Choose `Nat.succ k` vs `Nat.add 1 k` in a tight loop" | `ADR-INV-0025`, `KERNEL-LAW-03` | Use `Nat.succ k` when `k` is consumed by a structural `@Nat.rec` eliminator (`Expr::App(Const("Nat.succ"), k)` directly matches the `succ` arm); use `Nat.add 1 q` for arithmetic counters evaluated to `nat_lit` |
| "Eliminate `Classical.choice` and `Lean.ofReduceBool` from a proof" | `KERNEL-LAW-08`, `KERNEL-LAW-22`, `kernel_decide` | Replace `if`/`split` with `@Bool.rec`/`cond`; close concrete goals with 3-rung `kernel_decide` (`first | rfl | decide +kernel | omega`), never `native_decide` or `bv_decide` on strict 3-axiom lanes |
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
| "Sort lists inside `decide +kernel` without losing compiled `List.mergeSort` performance" | Fuel-bounded structural sort + `@[csimp]` back-redirect (`hex-dev-full/HexBasic/Sort.lean`) | Replace well-founded `List.mergeSort` with `@[expose]` `Hex.List.sort` (`sort.go` structural on `fuel = xs.length`, splitting at `(all.length + 1) / 2`), prove `sort_eq`, and register `@[csimp] theorem sort_eq_mergeSort : @sort = @List.mergeSort` |
| "Skip redundant `reduceModPow` in even-exponent quadratic Hensel steps without changing proofs" | Range-invariant canonicalization removal (`ZPoly.Canonical f m`, `hex-dev-full/HexHensel/SPEC/hex-hensel.md`) | Prove `0 <= coeff < m` is preserved by `addModSquare`/`subModSquare` (and `ofWP` readback); drop `reduceModPow` only at even `k` (odd `k` overshoots to `p^(k+1)`) inside a `@[csimp]` twin paired with the unchanged reference |
| "Construct literal `Perm` values cleanly and validate raw arrays in `O(n)`" | `by decide` default proof fields + `O(n)` scatter-inverse `@[csimp]` (`hex-dev-full/HexPermGroup/SPEC/hex-perm-group.md`) | Default both `Perm` proof fields to `:= by decide` so `Perm.mk #v[1, 2, 0]` / `{ vec := #v[1, 2, 0] }` needs no proof terms; compile checked construction via `@[csimp]` scattering a candidate inverse and checking both inverse identities, preserving rejection of wrong length, `>= n`, and duplicate entries |

---

### Table 3: Error / Kernel Bottleneck-First (`errors` Entry Point)

| Symptom / Elaborator Error / Bottleneck | Root Cause in `type_checker.cpp` / Lowering | Remediating Kernel Law(s) & Fix |
| :--- | :--- | :--- |
| `(deterministic) timeout at whnf, maximum number of heartbeats` | Unfolding `WellFounded.fix`/`brecOn`, parametric typeclass dictionaries in hot step (`WAVE-13 G1`), or unshared sibling WHNF trees | `KERNEL-LAW-06` (`@Nat.rec`), `KERNEL-LAW-23` (primitive `Nat.*` constants), `WAVE-13 G1` (monomorphize hot `def`) |
| `code generator does not support recursor 'Nat.rec' / 'Bool.rec'` | Raw `@Nat.rec` / `@Bool.rec` is fast in kernel WHNF (`rfl`), but Lean 4's LCNF native compiler requires structural `match` / `cond` | Use `@Nat.rec`/`@Bool.rec` only in kernel-evaluated `rfl` lanes, OR pair with a computable `@[csimp]` twin using `cond` + structural pattern matching (`KERNEL-LAW-07`, `KERNEL-LAW-08`) |
| Microbenchmark win (`-5%`) turns into full-file regression (`+3%`) | `ADR-INV-0025` Single-Consumer Isolation Paradox: microbench evaluated result directly to WHNF without realistic downstream consumer | Always benchmark inside the real consumer pipeline using `real - twinlit` PMU **sum-of-per-slot-medians-of-three** (`instructions:u`) |
| Wrong answer `0` when isolating lowest set bit with `x &&& (0 - x)` | Truncating `Nat` subtraction evaluates `0 - x = 0` for all `x : Nat`! Two's-complement `-x` only holds on `BitVec w` / `UInt64` | Never write `0 - x` on `Nat`! On `BitVec w` use `x &&& (-x)`; on `Nat` clear lowest bit via `x &&& (x - 1)` (for `x > 0`) or compute 1-bit shift overlap `x &&& (x >>> 1)` (`KERNEL-LAW-18B`) |
| `depends on axiom Lean.ofReduceBool` / `Lean.trustCompiler` | Proof invoked `native_decide`, `decide +native`, or `bv_decide` on a strict 3-axiom target | Switch to 3-rung `kernel_decide` (`first | rfl | decide +kernel | omega`) and verify with `#print axioms` |
| Native Rust/C++ port silently overflows or corrupts aliased buffer | Arbitrary-precision Lean `Nat`/`Int` lowered to fixed `u64`/`i64` without width guard, or in-place `out == lhs` clobbered before read | Enforce `checked-small -> NeedsWide` fallback to `GMP`/`rug`, snapshot aliased inputs before mutation, and run `#eval` vs native conformance vectors `N01..N12` |
| Kronecker polynomial packing regresses kernel time (`polydisc`) | Packing degrees into one huge `> 100`-limb `Nat` induces `O(L^2)` GMP multiplication overhead | Apply `KERNEL-LAW-29B` / `KERNEL-LAW-30`: keep coefficients in bounded limb tuples or subresultant PRS rather than monolithic Kronecker `Nat`s |
| Wide squaring misses `0.58x` GMP speedup or scalar `x ^ 2` regresses | Wrong choice between `Nat.pow x 2` and `Nat.mul x x` across limb regimes | Use `Nat.mul x x` on `< 2^63` scalars (`KERNEL-LAW-13B`) and `Nat.pow x 2` (`mpn_sqr`, `0.58x`) on wide `>= 30`-limb `Nat`s (`KERNEL-LAW-13`/`30`) |
| Kernel list dot product builds `below` tuples on every cons step | Structural equation compiler elaborates through `List.brecOn`/`Nat.brecOn` | Use `noncomputable List.rec` (`dotNat`) or `Nat.rec` (`iterUp`/`fuelRec`) paired with `@[csimp]`/`@[implemented_by]` compiled twins (`KERNEL-LAW-45`) |
| Delayed Barrett loop allocates tuple boxes or calls `UInt64.addCarry` extern | Accumulator passed as `UInt64 x UInt64` or via helper extern | Unbox `(lo, hi)` scalar arguments, inline carry `hi + (if lo + q < lo then 1 else 0)`, and use count-free `delayedDotRun` when `m < barrettWindow` (`KERNEL-LAW-46`) |
| `Matrix.modifyEntries` copies whole matrix on every row addition | Source row borrow keeps backing buffer refcount `> 1` | Hoist freshly materialized `Matrix.getRow A src` once per column/pivot so `rowAddFrom` mutates in place at `RC = 1`; prefer `Vector.swap`/`Vector.modify`/`Vector.map` over `getElem`+`set` (`KERNEL-LAW-47`) |
| `Lean.RArray` lookup is slower than `List` in kernel replay (e.g., `HS` `53.7s` vs `30.9s`) | Combining `Lean.RArray` with operator spellings (`&&&`, `>>>`, `|||`) instead of raw `Nat.*` triggers a severe kernel regression | Use raw `Nat.land`/`Nat.shiftRight`/`Nat.shiftLeft`/`Nat.lor`/`Nat.mul` with `Lean.RArray` (`HS` `10.2s` vs `13.9s`; `KERNEL-LAW-48`) |
| `maximum recursion depth` compiling large `List Nat` literal (`>= 256` elems) or monolithic replay OOM/timeout | Native codegen recurses on long list literals; single-declaration certs retain all intermediate WHNF work (`Co3` timeout `107s / 19.8 GB`) | Wrap large `List Nat` literals in `noncomputable def` and chunk certs into ~256-item declarations (`Co3` `114s` total, `8.6s` max decl, `5.0 GB` peak; `KERNEL-LAW-48`) |
| C `@[extern]` reads garbage field or pays RC inc/dec per call on proof-carrying context struct | C assumed `Prop` fields occupy ctor slots, or omitted `@&` so caller transfers ownership (`lean_obj_arg`) | Index only surviving data fields (`0, 1, ...`; `UInt64` byte offsets `0, 8` via `lean_ctor_get_uint64`), annotate context param `@&` (`b_lean_obj_arg`), and mirror any field reorder in C + native cross-checks (`HexArith.Montgomery.Redc`) |
| Compiled `Int.sign` allocates/copies positive multiprecision GMP magnitudes (or `@[csimp]` silently absent) | Constructor-based `Int.sign` converts magnitude to `Nat`; value `#guard` alone cannot detect missing compiler rewrite | Register `@[csimp] theorem Hex.Int.sign_eq_signImpl : @Int.sign = @signImpl` (`if z < 0 then -1 else if z = 0 then 0 else 1`, axioms `[propext, Quot.sound]`); assert `Lean.Compiler.CSimp.ext` mapping in `run_cmd` |
| Umbrella imports `@[csimp]` impl module, yet compiled bench stays slow | Silent compiler-replacement visibility drop leaves reference calls (`rowReduceWith`, `lowerCheck`, `dot`) in generated C; source import checks cannot see codegen | Run a post-build C-IR `@[csimp]` Verification Gate (`hex-dev-full/scripts/ci/check_rank_compiler.py`) over `.lake/build/ir/*.c`, asserting `ref_calls == 0` and expected `*Impl` call counts in `LEAN_EXPORT` caller bodies |
| `decide`/`rfl` gets stuck on `Array`/`Vector` equality, `ofFn`, `map`, or `zipWith` across a module boundary | Exposed core wrappers delegate to unexposed auxiliaries (`Array.instDecidableEqImpl`, derived `decEq`, `ofFn.go`, `map` loop, `zipWithMAux`) whose bodies are unavailable downstream | Add `scoped instance (priority := 1100)` / `@[expose]` `List`-routed shims inside `namespace Hex` (`HexBasic/ArrayDecEq.lean`, `HexBasic/OfFn.lean`) with `@[csimp]` back-redirects to `_root_.Array.*`/`_root_.Vector.*` (`Subsingleton.elim` for `DecidableEq`); remove when toolchain reaches Lean `v4.35.0-rc1` |
| `decide +kernel` stalls reducing `List.mergeSort` | Well-founded recursion / unexposed internals block kernel unfolding of core `List.mergeSort` | Replace on kernel paths with `@[expose]` structural `fuel = xs.length` `Hex.List.sort` (`hex-dev-full/HexBasic/Sort.lean`), prove `sort_eq`, and `@[csimp]` back to `_root_.List.mergeSort` for compiled code |
| Quadratic Hensel step pays redundant `reduceModPow` (or skips it unsafely on odd `k`) | Even `k` lands exactly at `p^k` (`ZPoly.Canonical f m`), whereas odd `k` overshoots to `p^(k+1)` | Prove `ZPoly.Canonical` (`0 <= coeff < m`) from `reduceModSquare` / `ofWP`, skip `reduceModPow` only for even `k` (keeping odd-`k` descent and root-leaf reduction) via `@[csimp]` paired with the unchanged spec (`hex-dev-full/HexHensel/SPEC/hex-hensel.md`) |
| Checked `Perm` builder is `O(n^2)`, accepts out-of-range indices via `% n`, or literal construction needs boilerplate proofs | Pairwise nodup check, silent modulo reduction, or manual proof args on `Perm.mk` | Default `Perm` proof fields to `:= by decide` (`Perm.mk #v[1, 2, 0]`); compile checked construction in `O(n)` by scattering a candidate inverse and verifying both inverse identities via `@[csimp]`, proved equal to the spec on both acceptance and rejection (exact length `n`, entries `< n`, distinct; `hex-dev-full/HexPermGroup/SPEC/hex-perm-group.md`) |

---

## 2. AltProof Routes 7..12 (Kernel WHNF, Constructive & Hardware Codegen Routes)

| Route ID | Family | Match Shape | Rewrite / Transformation Strategy | Yield & Cost Profile |
| :--- | :--- | :--- | :--- | :--- |
| **Route 7**: `algorithm-class-substitution` | `algorithm-class-substitution` | Exponential recursion, naive list enumeration, `List.filter Nat.Prime`, or division-heavy Bareiss elimination | Substitute O(N) / O(N log N) DP, single-pass `primeFactorsList`, or division-free subresultant PRS; prove `fastFn n = specFn n` | **15x-30x** reduction in kernel WHNF steps and `rfl` check time |
| **Route 8**: `kernel-friendly-term-design` | `kernel-friendly-term-design` | `WellFounded.fix`/`brecOn`, `ite` dictionary dispatch, nested `Prod.mk`, or polymorphic typeclasses in hot cones | Rewrite with direct `@Nat.rec` / `cond`, CPS or width-2 SWAR state, primitive `Nat.*` ops, and inline `nat_lit`s | **3x-10x** instruction reduction; avoids `1,600x..3,345x` parametric hot-step penalty |
| **Route 9**: `constructive-decidable-reduction` | `kernel-friendly-term-design` | `Classical.choice` or `Lean.ofReduceBool` leakage in decidable `Nat`/`Int`/`Bool` theorems | Replace classical `split`/`by_cases` with `@Bool.rec`, `Bool.and_eq_true`, `decide +kernel`, or `omega` (`kernel_decide`) | Strict `[propext, Classical.choice, Quot.sound]` (or purely constructive `[]`) axiom closure |
| **Route 10**: `closed-def-whnf-caching` | `kernel-friendly-term-design` | Closed masks, basis tables, or shift-add constants recomputed inside recursive step lambdas | Hoist to top-level closed `def` (`m_st->m_whnf` memoization) in hot kernels; keep human-readable `abbrev` formulas in cold spec/proof sections (`KERNEL-LAW-25B`) | Eliminates per-step closed-term re-reduction |
| **Route 11**: `gmp-swar-word-packing` | `algorithm-class-substitution` | Fixed-width integer/boolean lane arrays, cellular automata, or bounded-degree polynomial convolutions | Pack `k` lanes into one `64*m`-aligned GMP `Nat` word (Kronecker SWAR / ANF) and unroll fixed-trip blocks via binary doubling (`t0..t6`) | **15x-70x** kernel instruction speedup on bitboard and convolution workloads |
| **Route 12**: `proof-carrying-codegen` | `abstraction-concrete-duality` | Verified Lean `BitVec`/`Nat` SWAR kernel targeted at native Rust, C++20, MLIR, or CUDA `sm_89` execution | Prove `@[csimp]` / equivalence bridge in Lean; lower bitwise DAGs via `PolyBitOp` and guard multi-limb arithmetic via `exact` vs `checked-small -> NeedsWide` | Zero-UB hardware execution with bit-exact `#eval` conformance (`N01..N12`) |

---

## 3. Complete Catalog of the Kernel Optimization Laws (`KERNEL-LAW-01..31`)

> **Diagnostic Mapping Note**: `KERNEL-LAW-01..25B` (`39` base laws) plus the architectural/static laws `KERNEL-LAW-26..31` (`26`, `27/27A`, `28`, `29`, `29B`, `30`, `31`) align with `KernelLawAuditor` and `lean-analyzer`'s static diagnostic engine (`src/source_diagnostics.rs`). Note that `KERNEL-LAW-26..28` document both the auditor static checks (`26` constant derivation coverage, `27A` stale doc refs, `28` `maxRecStepLamNodes <= 30`) and the associated WHNF structural patterns (recursor shell specialization, tail-accumulator flattening, and macro AST DAG deduplication).

### Layer I: Memory, Reference Counting, and Substitution (`KERNEL-LAW-01` .. `KERNEL-LAW-05`)

1. **`KERNEL-LAW-01` (`KernelLaw01LetZetaTax`) -- Single-Use `let` Zeta-Expansion Tax**
   - **Kernel Mechanism**: In `type_checker.cpp`, every `Expr::Let` inside a step lambda allocates a node and triggers `instantiate_rev` substitution during zeta-reduction. Moreover, in lazy branches (`@Bool.rec`), hoisting a `let` above the branch forces eager binding construction on paths that discard it.
   - **Rule**: Inline every local `let x := e` referenced at most once on any dynamically taken execution path.

2. **`KERNEL-LAW-01B` (`KernelLaw01bDagSharing`) -- Multi-Use `let` DAG Pointer Sharing (PMU-Qualified)**
   - **Kernel Mechanism**: Binding `let x := e` shares the `Expr` pointer across multiple occurrences in `instantiate_rev`, avoiding duplicate WHNF reduction of `e`. However, `Expr::Let` + `instantiate_rev` itself costs instructions on every step.
   - **Rule**: Use `let x := e` only when `e` is a genuinely expensive compound or multi-limb expression dynamically evaluated `>= 2` times on the active branch, and verify net savings via `real - twinlit` PMU (`catalan` `+12.27%` and `partition` `+4.399%` regressed when over-sharing cheap scalar expressions).

3. **`KERNEL-LAW-01C` (`KernelLaw01cSiblingWhnfCse`) -- Sibling WHNF Common Subexpression Elimination**
   - **Kernel Mechanism**: Lean's `m_whnf` cache memoizes closed constants and specific `Expr` pointers, NOT arbitrary open sibling subtrees `g (f x) (h (f x))` constructed separately.
   - **Rule**: Hoist repeated non-trivial open sibling calls `f x` into a shared `let fx := f x` before constructing the outer application.

4. **`KERNEL-LAW-02` (`KernelLaw02ClosedSubtreeHoist`) -- Closed Subtree Hoisting (`m_st->m_whnf` Cache)**
   - **Kernel Mechanism**: Closed `Expr::Const` declarations (zero free variables / loose `bvar`s) have their WHNF result memoized once per kernel invocation in `m_st->m_whnf`. Open expressions inside lambdas re-reduce on every iteration.
   - **Rule**: Hoist closed masks, basis constants, and lookup words out of recursive lambdas into top-level closed `def`s (or inline pre-evaluated raw `nat_lit` numerals; see `KERNEL-LAW-25B`).

5. **`KERNEL-LAW-02B` (`KernelLaw02bInnerBinderOrder`) -- Invariant-Outermost Binder Ordering**
   - **Kernel Mechanism**: Beta-reduction `instantiate_rev` copies the lambda spine underneath the substituted binder; varying outer arguments copies inner invariant lambdas repeatedly.
   - **Rule**: Place loop-invariant parameters outermost (or specialize them directly in hot kernels) and vary only the innermost state/accumulator binders on `@Nat.rec`.

6. **`KERNEL-LAW-03` (`KernelLaw03ConstantLeftOp`) -- `Nat.add` / `Nat.mul` Small-Constant LHS Placement**
   - **Kernel Mechanism**: When one operand is a small constant (`1 + acc` or `Nat.add 1 q`) and the expression may be inspected symbolically or partially reduced before full `nat_lit` folding, placing the small constant on the non-recursive LHS avoids blocked RHS structural unfolding, while for pure `nat_lit` values `Nat.add 1 q` dispatches directly to C++ `nat_lit` addition (`ADR-INV-0025`).
   - **Rule**: Standardize non-structural arithmetic increments on `Nat.add 1 q` (and structural `@Nat.rec` step indices on `Nat.succ k`; see Section 4.1).

7. **`KERNEL-LAW-03B` (`KernelLaw03bConstantLeftPow2Mask`) -- Power-of-Two Bitmask Canonicalization**
   - **Kernel Mechanism**: `Nat.mod n (2^k)` calls general GMP division `mpz_tdiv_r`, whereas `Nat.land n mask` masks the low limb(s) directly.
   - **Rule**: Replace `% (2^k)` with `Nat.land n mask` where `mask = 2^k - 1` is a raw `nat_lit` or hoisted closed `def`.

8. **`KERNEL-LAW-04` (`KernelLaw04PointFreeEtaWrapper`) -- Point-Free Eta Wrapper & Final-Arg Context Contraction**
   - **Kernel Mechanism**: Eta-expanded closures `fun x => f x` allocate an extra lambda frame and require one extra beta-reduction per step (`-354k` instructions saved on `primecount(10000)` by contracting final-argument step wrappers).
   - **Rule**: Eta-reduce `fun x => f x` to `f` in `@Nat.rec` / fold combinators and inline single-forwarding step wrappers.

9. **`KERNEL-LAW-05` (`KernelLaw05SharedAbbrevMotive`) -- Shared `abbrev` Motive Compression**
   - **Kernel Mechanism**: Repeating complex function-type motives across `@Nat.rec` / `@Bool.rec` nodes inflates `Expr` DAG size and type-inference work.
   - **Rule**: Factor multi-arrow recursor motives into a shared `abbrev Motive := ...`.

---

### Layer II: Inductive & Recursor Dispatch (`KERNEL-LAW-06` .. `KERNEL-LAW-12B`)

10. **`KERNEL-LAW-06` (`KernelBrecOnTax`) -- Direct `@Nat.rec` Over Equation-Compiler `brecOn` / `WellFounded.fix`**
    - **Kernel Mechanism**: Functions compiled via `termination_by` or course-of-values `brecOn` allocate `Below` tuples and accessibility proof terms on every step during `whnf`. Even structural equation-compiler wrappers add auxiliary `_unary` / `brecOn` plumbing compared to raw `@Nat.rec`.
    - **Rule**: In kernel-scored `rfl` definitions, write direct `@Nat.rec` eliminators. *(Compiler Dual-Use Caveat)*: Lean 4's native LCNF compiler rejects raw `@Nat.rec` unless marked `noncomputable` or paired with a computable `@[csimp]` twin (`KERNEL-LAW-07`).

11. **`KERNEL-LAW-07` (`KernelLaw07CsimpDualPath`) -- `@[csimp]` Computable Twin & Dual-Path Architecture**
    - **Kernel Mechanism**: Clean inductive specs (`specFn`) make human review and Mathlib proofs easy, whereas monomorphic SWAR/tail-recursive kernels (`fastFn`) maximize runtime and WHNF speed.
    - **Rule**: Pair `specFn` with `fastFn` via `@[csimp] theorem specFn_eq_fastFn : @specFn = @fastFn` for native LCNF execution, and use `rw [specFn_eq_fastFn]; rfl` for fast kernel proof checking.

12. **`KERNEL-LAW-08` (`KernelLaw08BoolRecOverIte`) -- `@Bool.rec` / `cond` Over `ite` (`Decidable` Elimination)**
    - **Kernel Mechanism**: `if p then t else e` (`ite`) synthesizes a `Decidable p` dictionary and reduces its proof payload in WHNF. Note carefully the argument order of `@Bool.rec`: `@Bool.rec motive falseBranch trueBranch condBool` (`false` arm FIRST, `true` arm SECOND!), whereas `cond condBool trueBranch falseBranch` puts `true` first and is natively supported by Lean 4's LCNF code generator.
    - **Rule**: Replace `ite`/`dite` in hot computational defs with `@Bool.rec` (for minimum WHNF overhead in `rfl`-only kernels, taking extreme care with `false`-first argument order) or `cond` (when native LCNF compilation is also required). Never auto-rewrite `ite` without verifying both branch types and argument order.

13. **`KERNEL-LAW-09` (`KernelLaw09UnboxedProductSpine`) -- Unboxed Product Spine (`Prod.mk` Elimination)**
    - **Kernel Mechanism**: Returning `(a, (b, c))` constructs heap `Prod.mk` nodes and forces `Prod.fst`/`Prod.snd` projection reductions every iteration.
    - **Rule**: Eliminate nested `Prod` tuples in hot loops via CPS scalar passing (`KERNEL-LAW-10`) or packed SWAR `Nat` words (`KERNEL-LAW-15`, `KERNEL-LAW-24`).

14. **`KERNEL-LAW-10` (`KernelLaw10CpsPairElim`) -- CPS Continuation Pair Elimination & Danvy Refunctionalized Closed CPS**
    - **Kernel Mechanism**: Passing state registers as curried arguments to a continuation `k a b c` keeps scalars on the WHNF stack without constructor boxing. Danvy-style refunctionalized closed CPS continuations (`-20.72%` instructions on `bell(60)`) further avoid closure allocation when the continuation family is closed.
    - **Rule**: Replace multi-return tuple helpers with CPS `f x (fun a b => ...)` or refunctionalized closed CPS steps.

15. **`KERNEL-LAW-11` (`KernelLaw11InductivePreHoist`) -- Inductive Step Pre-Hoisting**
    - **Kernel Mechanism**: Expressions inside `@Nat.rec` step lambdas `(fun k ih => ...)` that depend on neither `k` nor `ih` are re-substituted and re-evaluated `N` times.
    - **Rule**: Hoist every `k`/`ih`-invariant expression outside `@Nat.rec`.

16. **`KERNEL-LAW-12` (`KernelLaw12DirectNatRecSign`) -- Direct `@Nat.rec` Parity/Sign Tracking Over `Int`**
    - **Kernel Mechanism**: `Int` operations case-split on `Int.ofNat` vs `Int.negSucc` and allocate constructor wrappers on every arithmetic op in the kernel.
    - **Rule**: Represent alternating signs `(-1)^k` or signed accumulators via boolean parity flags or separate `(posSum, negSum : Nat)` registers in `@Nat.rec`, subtracting once at the outer boundary.

17. **`KERNEL-LAW-12B` (`KernelLaw12bUnboxedQuotientSignDiff`) -- Unboxed Quotient / Division-Free Rational Triples**
    - **Kernel Mechanism**: `Rat`, `ZMod`, and Bareiss exact division (`Int.ediv`, `NR-026` `8.4x` regression) invoke GCD or division normalization at every intermediate step.
    - **Rule**: Keep intermediate rational/polynomial states as unnormalized `Nat` tuples `(numPos, numNeg, den)` or division-free subresultant pseudo-remainders, normalizing only at output.

---

### Layer III: Native GMP Big-Nat & SWAR (`KERNEL-LAW-13` .. `KERNEL-LAW-16B`)

18. **`KERNEL-LAW-13` (`KernelLaw13MultiLimbSquare`) -- Multi-Limb GMP Squaring Window (`>= 30` Limbs)**
    - **Kernel Mechanism**: Lean's `nat_lit * nat_lit` calls GMP `mpz_mul(r, a, b)`. When `a` and `b` share the exact same `Expr`/`mpz` pointer (`let y := x; Nat.mul y y`), GMP dispatches to `mpn_sqr`, beating `mpn_mul_n` via Karatsuba/Toom22 squaring **only above GMP's squaring threshold** (`SQR_TOOM2_THRESHOLD` ~ 28-32 limbs, i.e., `>= 1,800..2,048` bits). In its own multi-limb window (e.g., giant modular exponentiation / Catalan / Fibonacci doubling above 32 limbs), pointer-shared squaring saves **`-14% .. -21%`** (`NR-076` own-window qualification).
    - **Rule**: Bind `let y := expr; Nat.mul y y` when `expr` is non-trivial AND operands exceed ~30 GMP limbs (`>= 2,048` bits).

19. **`KERNEL-LAW-13B` (`KernelLaw13bSingleLimbSquare`) -- Small / Single-Limb Squaring (`< 20` Limbs)**
    - **Kernel Mechanism**: Below ~20 limbs (and especially for single-limb `< 2^62` boxed/unboxed scalars), `mpn_sqr_basecase` offers negligible advantage over `mpn_mul_basecase` while allocating an extra `Expr::Let` incurs `KERNEL-LAW-01` zeta overhead. Never write `x ^ 2` (`Nat.pow x 2`), which unfolds recursion steps!
    - **Rule**: For already-bound variables `x`, always write `Nat.mul x x` directly; for small (<20 limb) expressions, avoid introducing single-purpose `let` wrappers unless `expr` itself is expensive to compute.

20. **`KERNEL-LAW-14` (`KernelPowerOfTwoDivMod`) -- Power-of-Two `Nat.shiftRight` and `Nat.land` + Branch-Free Low-Bit Cut**
    - **Kernel Mechanism**: `Nat.shiftRight n k` (`n >>> k`) and `Nat.land n mask` (`n &&& mask`) avoid GMP division `mpz_tdiv_qr`. Furthermore, Lean's truncating `Nat.sub` gives a **branch-free low-bit cut/mask**: when cutting at bit `k` after shifting by `s`, `(1 <<< (Nat.sub k s)) - 1` automatically evaluates to `0` whenever `k <= s` without an `if`/`Bool.rec` branch! Conversely, when `a < 2^(k - s)` frequently holds on multi-limb words, a conditional skip-to-plain-shift avoids constructing large shift masks.
    - **Rule**: Replace `/ 2^k` and `% 2^k` with `Nat.shiftRight` and `Nat.land`, and exploit `Nat.sub k s = 0` for branch-free low-shift masking.

21. **`KERNEL-LAW-14B` (`KernelLaw14bGmpHornerAsymmetry`) -- Balanced Binary-Splitting Over Asymmetric Horner Packing**
    - **Kernel Mechanism**: Packing `N` lanes via sequential Horner `acc * B + d_i` performs `N` multiplications against a linearly growing `O(N)`-limb accumulator (`O(N^2)` limb ops), whereas balanced binary tree merging (`lo ||| (hi <<< halfWidth)`) performs `O(N log N)` limb copies aligned to word boundaries.
    - **Rule**: Pack large output arrays or multi-thousand-digit witnesses via balanced binary tree shifts rather than linear Horner accumulation.

22. **`KERNEL-LAW-14C` (`KernelLaw14cBitwiseSubpipeline`) -- Pure Bitwise Sub-Pipeline Fusion**
    - **Kernel Mechanism**: Interleaving arithmetic `Nat.add`/`Nat.sub` inside bitwise masking chains forces carry/borrow propagation across GMP limbs and prevents constant mask folding.
    - **Rule**: Fuse consecutive shifts and masks (`(x >>> a) >>> b` -> `x >>> (a + b)`, `(x &&& m1) &&& m2` -> `x &&& (m1 &&& m2)`) and isolate carry-producing arithmetic to explicit sync points.

23. **`KERNEL-LAW-15` (`KernelLaw15SwarWordPacking`) -- Kronecker / SWAR Multi-Lane Word Packing**
    - **Kernel Mechanism**: A single GMP `Nat` word `sum_{i=0}^{k-1} a_i * 2^(i*b)` (with `b` chosen strictly above `ceil(log2(max_lane_val + 1))` to prevent inter-lane carry bleed) executes `k`-lane vector addition (`Nat.add`) or `k x k` polynomial convolution (`Nat.mul`, Kronecker substitution) in **one kernel primitive call**.
    - **Rule**: Pack bounded DP rows, histogram counters, and polynomial coefficients into SWAR `Nat` words with proven carry-free lane widths.

24. **`KERNEL-LAW-16` (`KernelLaw16FixedTripUnroll`) -- Binary-Doubling Combinators (`t0..t6`) Over Manual Copy-Paste**
    - **Kernel Mechanism**: Unrolling `2^m` steps via `t0 := step`, `t1 x := t0 (t0 x)`, ..., `t6 x := t5 (t5 x)` (optionally pre-unfolded via elaboration macros `preunfold%` / `unroll_top%`) eliminates `@Nat.rec` step dispatch while keeping term DAGs compact and human-auditable.
    - **Rule**: Express fixed-trip inner unrolling via binary-doubling combinators rather than monolithic copy-pasted blocks.

25. **`KERNEL-LAW-16B` (`KernelLaw16bGmpLimbAlignment`) -- 64-Bit GMP Limb Boundary Alignment**
    - **Kernel Mechanism**: GMP stores big integers in 64-bit `mp_limb_t` arrays. Shifts `<<< (64 * m)` and `>>> (64 * m)` execute pure word-aligned `mpn_copyi` without cross-limb `mpn_lshift`/`mpn_rshift` funnel shifts.
    - **Rule**: Pad SWAR lane widths `b` (or super-lane block widths) to multiples of `64` bits (`64, 128, 192, 256`) whenever limb growth remains sub-quadratic.

---

### Layer IV: Decision Diagrams, Boolean Algebra, and Search (`KERNEL-LAW-17` .. `KERNEL-LAW-20`)

26. **`KERNEL-LAW-17` (`KernelLaw17CbvStateCanonical`) -- Flat CBV Word State Over Tree-Recursive List Enumeration**
    - **Kernel Mechanism**: Tree-recursive backtracking over `List` / `Array` states allocates O(branching^depth) constructor spines and suffers catastrophic WHNF GC/substitution churn. Encoding states as canonical packed `Nat` words enables O(1) equality/order comparison and flat iterative frontier sweeps.
    - **Rule**: Never use tree-recursive list backtracking in hot kernel solvers; canonicalize states into packed CBV `Nat` words and advance layer-by-layer (`ReadClipped` bounded-window reads when scanning fixed-radius neighborhoods).

27. **`KERNEL-LAW-18` (`KernelLaw18FrontierZddMask`) -- Frontier Bitset / ZDD Transfer-Matrix Compression**
    - **Kernel Mechanism**: Grid/graph counting problems (polyominoes, Hamiltonian paths, independent sets, bounded-height transfer matrices such as four-row height `<= 11` certificates) have exponentially many paths but small boundary frontiers representable as packed ZDD / bitset words.
    - **Rule**: Compress DP frontiers into packed bitsets or canonical ZDD node tables updated via word-level transitions.

28. **`KERNEL-LAW-18B` (`KernelLaw18bSingleBitPopcount`) -- `Nat`-Safe Bit Popcount & 1-Bit Shift Overlap (`w &&& (w >>> 1)`)**
    - **Kernel Mechanism**: **CRITICAL SOUNDNESS RULE**: Never write `x &&& (0 - x)` on `Nat`! Because `Nat.sub` truncates at zero, `0 - x = 0` for all `x : Nat`, silently collapsing `x &&& (0 - x)` to `0`! Two's-complement lowest-bit isolation `x &&& (-x)` is valid **only** on fixed-width `BitVec w` / `UInt64`. On `Nat` bitboards:
      * Clear lowest set bit (for `x > 0`): `Nat.land x (Nat.sub x 1)`.
      * Detect/count adjacent horizontal/vertical cell overlaps in 1 instruction: `let overlap := Nat.land w (Nat.shiftRight w stride)` followed by SWAR parallel popcount (or Kernighan loop bounded by popcount).
    - **Rule**: Use `Nat.land x (Nat.sub x 1)` or shift-overlap `Nat.land w (Nat.shiftRight w s)` on `Nat` words; restrict `-x` bit-tricks strictly to `BitVec w`.

29. **`KERNEL-LAW-19` (`KernelLaw19CombinedLookaheadGuard`) -- Combined Bitwise Lookahead Guard**
    - **Kernel Mechanism**: Chaining `k` sequential `@Bool.rec` feasibility tests evaluates `k` branches per candidate; packing all conflict/boundary masks into one word tests `(candMask &&& conflictMask) == 0` in a single `Nat.beq`.
    - **Rule**: Pre-OR all forbidden-cell, border, and occupancy masks into a single `conflictMask` before inner candidate checks.

30. **`KERNEL-LAW-19B` (`KernelLaw19bZeroMaskPrune`) -- Early Zero-Mask Short-Circuit Pruning**
    - **Kernel Mechanism**: Entering a recursive/step body when `availMask == 0` wastes full binder instantiation and mask unpacking for dead states.
    - **Rule**: Gate recursion immediately on `Nat.beq availMask 0` before computing child state transitions.

31. **`KERNEL-LAW-20` (`KernelLaw20AnfZhegalkinRotation`) -- Algebraic Normal Form (ANF / Zhegalkin) Word-Level Boolean Evaluation**
    - **Kernel Mechanism**: Per-bit `match`/`if` transition tables cost `O(W)` branches per word; Algebraic Normal Form over `Nat.xor`, `Nat.land`, `Nat.lor`, and bit shifts updates all `W` cells in parallel (e.g., Rule 110 `(c ||| r) ^^^ (l &&& c &&& r)` -> `36.48x..70x` WHNF speedup).
    - **Rule**: Compile finite boolean truth tables into minimal-gate ANF word polynomials over shifted `Nat`/`BitVec` lanes.

---

### Layer V: Verification, Anti-Gating, Duality & Clean-Code (`KERNEL-LAW-21` .. `KERNEL-LAW-31`)

32. **`KERNEL-LAW-21` (`KernelLaw21HeuristicListPerm`) -- Decoupled `List.Perm` / Certificate Equivalence Over Ordered Search**
    - **Kernel Mechanism**: Reordering search variables (e.g., fail-first / MRV column ordering in exact cover or SAT) dramatically shrinks the runtime search tree, while proving equivalence directly on the heuristic recursion is intricate. Bridging the reordered solver to the canonical solver via a cold `List.Perm` invariance theorem (`fold_perm` over commutative-associative state joins) costs **zero** runtime WHNF instructions.
    - **Rule**: Run fail-first / symmetry-broken orderings in the hot `def` and justify equivalence in the cold proof section via `List.Perm` or witness certificate checking.

33. **`KERNEL-LAW-22` (`KernelLaw22ZeroPropRuntimeCone`) -- Zero `Prop` / `Fin` / `Subtype` in the Hot Computation Cone**
    - **Kernel Mechanism**: Passing `Fin n` (`⟨val, isLt⟩`), `{x : Nat // P x}`, or `h : x < n` through a hot `def` forces `whnf` to construct and substitute proof terms inside computational steps.
    - **Rule**: Keep every type in the transitive dependency cone of `Submission.impl` strictly free of `Prop`, `Fin`, and `Subtype`; state invariants as external theorems over raw `Nat` / `Bool` / `BitVec`.

34. **`KERNEL-LAW-22B` (`KernelLaw22bHotColdSeparation`) -- Strict Hot Computation Section vs Cold Proof Section Separation**
    - **Kernel Mechanism**: Mixing helper lemmas, `abbrev` spec aliases, or Mathlib tactics into hot `def` bodies risks accidental unfolding of heavy terms during `rfl`.
    - **Rule**: Partition modules into: (1) Named Spec Constants (`abbrev`, cold), (2) Hot Computational Kernel (`def`, raw `Nat.*` + inline `nat_lit`s), and (3) Cold Equivalence & Soundness Proofs (`theorem`).

35. **`KERNEL-LAW-22C` (`KernelLaw22cNamedRecursorBinders`) -- Domain-Named Recursor Binders & Explicit Motive Annotations**
    - **Kernel Mechanism**: Anonymous `(fun _ ih => ...)` or single-letter shadowed `@Nat.rec` spines cause off-by-one bugs between remaining fuel `rem` and upward step index `k`, and confuse human/council auditors.
    - **Rule**: Name every `@Nat.rec` binder by its exact role (`fun stepIdx accWord => ...`) and document bit-field invariants at each loop header.

36. **`KERNEL-LAW-23` (`KernelLaw23ZeroTypeclassHotCone`) -- Zero Typeclass Dictionaries in the Hot Cone**
    - **Kernel Mechanism**: Operators `+`, `-`, `*`, `<<<`, `>>>`, `&&&`, `|||`, `^^^`, `==` elaborate to `HAdd.hAdd instHAddNat ...`, requiring dictionary projection unfolding on every step in `whnf`.
    - **Rule**: In hot kernel loops evaluated by `rfl`, invoke primitive kernel constants directly (`Nat.add`, `Nat.sub`, `Nat.mul`, `Nat.shiftLeft`, `Nat.shiftRight`, `Nat.land`, `Nat.lor`, `Nat.xor`, `Nat.beq`, `Nat.ble`).

37. **`KERNEL-LAW-24` (`KernelLaw24OptimalCpsArity`) -- SWAR Width-2 + 1-Bit Step Optimum & Bounded CPS Arity (`<= 6`)**
    - **Kernel Mechanism**: Empirical PMU sweeps across bitboard/convolution kernels show a sharp Pareto sweet spot: **width-2 SWAR register pairs (`loWord`, `hiWord`) with 1-bit elementary shifts** outperform width-1 (excessive loop trips), width-3, and width-4 (register-spill / `instantiate_rev` arity growth + multi-limb mask overhead), while general CPS continuations peak at `2..6` scalar arguments.
    - **Rule**: Prefer width-2 packed register pairs + 1-bit step transitions on bitboard recurrences, and cap general CPS accumulator arity at `<= 6` scalars.

38. **`KERNEL-LAW-25` (`KernelLaw25ModuleHeaderHumanization`) -- Mandatory Four-Section Module Header & Bit-Layout Diagram**
    - **Kernel Mechanism**: Auditable kernel submissions require explicit documentation of: `## 1. Objective`, `## 2. Architecture & Bit Layout`, `## 3. Kernel Cost Analysis`, and `## 4. Verification Contract`.
    - **Rule**: Include the 4-section module header and ASCII bit-lane diagram in every kernel / SWAR module.

39. **`KERNEL-LAW-25B` (`KernelLaw25bAbbrevLiteralExtraction`) -- Raw `nat_lit` in Hot Defs + Section-1 `abbrev` Spec Pins**
    - **Kernel Mechanism**: Referencing a `reducible` `abbrev` formula (like `abbrev mask := (1 <<< 64) - 1`) inside a hot `@Nat.rec` step **re-unfolds the formula on every step**! Conversely, bare magic numbers in specs are unreadable.
    - **Rule**: Define readable `abbrev` formulas in Section 1 (cold spec), place **pre-computed raw `nat_lit` numerals** (or closed `def` constants cached in `m_st->m_whnf`) inside Section 2 hot `def`s, and connect them in Section 3 with a zero-runtime-cost `theorem hotMask_eq_specMask : hotMask = specMask := rfl` pin!

40. **`KERNEL-LAW-26` (`KernelLaw26DerivationCoverage` / `KernelLaw26RecursorShellSpecialization`) -- Constant Derivation Coverage & Recursor Shell Specialization**
    - **Kernel Mechanism**: Literals `>= 2^16` without derivation formulas or `CONSTANTS-GUIDE` anchors undermine auditability; simultaneously, inline branching lambdas (`Bool.rec`, `Int.rec`) inside `@Nat.rec` exceeding 30 AST nodes force repeated substitution per step.
    - **Rule**: Supply mathematical derivation formulas (or a `CONSTANTS-GUIDE` anchor) for every literal `>= 2^16`, factor branching step bodies into first-order helper `def`s, and keep 100% branch-free arithmetic step bodies inline (`m_st->m_whnf`).

41. **`KERNEL-LAW-27` / `KERNEL-LAW-27A` (`KernelLaw27StaleDocRef` / `KernelLaw27ConstantVectorFlattening`) -- Docstring Hygiene & Unboxed Tail Accumulators**
    - **Kernel Mechanism**: Stale backticked identifiers in docstrings/`#verso` notes mislead auditors; structurally, unpacking/repacking `Prod.rec`/`WPair.rec` inside recursor steps and non-constructor `Nat.add 1 k` thunks incur $\Theta(s^2)$ traversal tax.
    - **Rule**: Eliminate stale docstring/`#verso` symbol references (`27A`), keep accumulators eliminated by `@Nat.rec` in `Nat.succ` constructor-normal form, and flatten multi-variable state into unboxed tail arguments.

42. **`KERNEL-LAW-28` (`KernelLaw28RecStepSize` / `KernelLaw28TwinlitMacroDeduplication`) -- `maxRecStepLamNodes <= 30`, Macro Deduplication & `twinlit` Differential**
    - **Kernel Mechanism**: Elaboration-time macro duplication inflates kernel AST size exponentially and breaks DAG sharing; branching recursor step lambdas above 30 AST nodes degrade step substitution.
    - **Rule**: Keep branching recursor step-lambda bodies `<= 30` AST nodes, factor repeated macro subtrees into closed helper `def`s, and measure pure kernel cost via the proof-irrelevant `real - twinlit` differential `(impl n = impl n) /\ (v = v)` (`⟨rfl, rfl⟩`).

43. **`KERNEL-LAW-29` & `KERNEL-LAW-29B` (`KernelLaw29AntiGatingCutoff` / `KernelLaw29bStructuralRegime`) -- Anti-Gating Ban vs Authentic Hardware/Math Regimes & Kronecker Refutation**
    - **Kernel Mechanism**: Artificial contest-band cutoffs (for example branching at `n <= 961` to a slow quadratic fallback) game benchmarks without genuine algorithmic improvement (`KERNEL-LAW-29`). Conversely, authentic Timsort-style transitions dictated by mathematical structure, `lean_box` `< 2^63` scalar vs multi-limb `mpz_t`, or GMP thresholds are valid (`KERNEL-LAW-29B`). Notably, empirical `polydisc` benchmarking refutes naive Kronecker substitution when packing multivariate coefficients into one multi-hundred-limb `Nat` inflates `O(L^2)` GMP multiplication beyond bounded limb arrays or subresultant PRS.
    - **Rule**: Never insert hardcoded contest-band cutoffs with slow fallbacks (`KERNEL-LAW-29`); dispatch cleanly on intrinsic mathematical or word-width regime boundaries (`KERNEL-LAW-29B`) and reject monolithic Kronecker huge-`Nat` packing when multi-limb multiplication cost dominates.

44. **`KERNEL-LAW-30` (`KernelLaw30ZeroLookupTable`) -- Dynamic Evaluation, Zero Lookup Tables, Wide `Nat.pow x 2` (`0.58x`) & Linear `O(L)` Limb Scaling**
    - **Kernel Mechanism**: Precomputed prime/answer tables (`[11, 13, ...]`) and inline constants `> 2^64` in computational cones substitute memory lookup for algorithmic reduction. Separately, GMP exhibits a sharp crossover across operand widths: on `< 2^63` scalars `Nat.mul x x` avoids `pow` overhead, whereas on wide multi-limb `Nat`s (`>= 30` limbs) **`Nat.pow x (nat_lit 2)` dispatches `mpz_pow_ui -> mpn_sqr`, executing in `0.58x` the instructions of `Nat.mul x x`**! Moreover, single-limb (`< 2^64`) x multi-limb products scale linearly **`O(L)`** via `mpn_mul_1`, avoiding `O(L^2)` multi-limb x multi-limb convolution.
    - **Rule**: Eliminate hardcoded lookup tables and unboxed `> 2^64` constants from Section-2 cones (`KERNEL-LAW-30`, using dynamic sieves per `@lean-asymptotic-algorithms`); use `Nat.pow x 2` on wide multi-limb `Nat`s vs `Nat.mul x x` on `< 2^63` scalars, and preserve `O(L)` single-limb multipliers wherever possible.

45. **`KERNEL-LAW-31` (`KernelLaw31Section123Duality`) -- Section 1/2/3 Abstraction-Concrete Duality & Discovery `grind`/EqSat vs `no-grind` Submission Boundary**
    - **Kernel Mechanism**: Conflating abstract specs (`Prop`, typeclasses) with concrete hot `def`s creates `1,600x..3,345x` WHNF slowdown, while leaving discovery automation (`grind`, `egg`, CP-SAT search) on strict submission paths risks `Lean.ofReduceBool`, excess axioms, or elaboration timeouts.
    - **Rule**: Enforce strict Section 1 (`abbrev` cold specs) / Section 2 (monomorphic zero-`Prop` kernel `def`s) / Section 3 (`rfl` / `@[csimp]` proof bridge + `kernel_decide`) separation (`KERNEL-LAW-31`), and run `grind`/e-graph/CP-SAT strictly in offline discovery while materializing clean `no-grind` 3-axiom proofs (`[propext, Classical.choice, Quot.sound]`).

46. **`KERNEL-LAW-32` (W35-A) -- Unpacked `@Nat.rec` Continuations (No `List.cons`/`List.rec` Repacking Across Steps)**
    - **Kernel Mechanism**: Repacking loop state into `List.cons` and destructuring via `List.rec` across `@Nat.rec` continuations forces heap-style constructor allocation and pattern-match iota steps on every iteration. Passing unpacked scalar/register arguments directly into the continuation removes the intermediate container overhead.
    - **Verified W35 Evidence (`real - twinlit` `instructions:u`)**:
      - **`polydisc` (subresultant PRS)**: Unpacked PRS continuation (`normalResultantGoUnpacked` / `prsStepUnpacked`) achieved **`-1.408%`** `SUM6` vs W34 (`D5b -2.082%`).
      - **`fib` (base-4 terminal Takahashi)**: Unpacked-continuation fused 2-bit base-4 schedule (`stepR4_even_m%` / `stepR4_odd_m%`, motive `R2`) achieved **`-0.78%`** `CANON6` / **`-1.03%`** `JITTER6` vs W34.
    - **Rule**: Keep `@Nat.rec` loop state unpacked in continuation arguments (`<= 6` scalar registers) rather than consing/repacking `List` or `Prod` wrappers per step.

47. **`KERNEL-LAW-33` (W35-B) -- Zero-`let` 2-Step `@Nat.rec` Unrolling & Unified Direct Dispatch**
    - **Kernel Mechanism**: Unrolling `@Nat.rec` by 2 steps halves structural iota-reduction overhead, but retaining `let` bindings inside the unrolled step body reintroduces `Expr::Let` zeta-reduction and substitution overhead on every iteration. Combining zero-`let` 2-step `@Nat.rec` unrolling with hoisted invariant shifts and unified low-depth direct dispatch (e.g., Wheel-11/14 direct dispatch or 0-quotient packed limbs) eliminates both control-flow and zeta overhead.
    - **Verified W35 Evidence (`real - twinlit` `instructions:u`)**:
      - **`permanent`**: Zero-`let` 2-row unrolled `Nat.rec` (`polyLoop2NoLet` / `polyStep2NoLet`) achieved **`-1.29%`** `R3` (`d=16`) / **`-0.93%`** `SUM15` vs W34.
      - **`primecount`**: Unified Wheel-11/14 direct dispatch (`W11_1024_dir` + outlined `W14_1024_hi_dir`) + unrolled `p=43` Mersenne sieve + zero-`let` 2-step `sieveLoop2` achieved **`-27.4%`** `PUB6` / **`-33.1%`** `N2048` / **`-18.2%`** `N3000` vs W34.
      - **`mertens`**: Unified 16-limb 0-quotient `P21_128_dir` + hoisted shift `s = Nat.mul 8 (Nat.land 511 n)` + zero-`let` 2-step `loopWin2` SWAR achieved **`-8.26%`** `PUB6` / **`-1.98%`** `JITTER6` / **`-5.17%`** `N1024` vs W34 (15/15 inputs improved).
    - **Rule**: When 2-step unrolling a hot `@Nat.rec` loop, pass intermediate step results via first-order helper arguments with **zero inner `let` bindings**, hoist invariant bit-shifts outside the loop, and flatten shallow dispatch trees.

48. **Phase-27 `r1`-Block-Skip + 3-Layer Sharded GMP-Native `decide +kernel` Pattern (Large Finite-State Transfer Verifiers)**
    - **Kernel Mechanism**: Monolithic `decide +kernel` checks over `>= 10^5` quotient states or `~10^6` table entries exhaust default heartbeats and elaboration RAM, while `Nat.bitwise` calls add avoidable kernel reduction overhead when state transitions are already indexed as contiguous `Nat` blocks.
    - **Architecture (3 Layers + `O(1)` `r1`-Block Skip)**:
      1. **Layer 1 (Parallel `NatTree` Data Shards)**: Partition large lookup tables (`canonIdxTree`, `validRow1/2Tree`, `swapRowIdxTree`, `revRowIdxTree`, `cwWeightTree`) into balanced `NatTree` shards (`Data0..k`) combined by a thin umbrella module so each shard elaborates in parallel within default memory/heartbeat limits.
      2. **Layer 2 (100% GMP-Native `div`/`mod` + `O(1)` `r1`-Block-Skip Verifier)**: Replace `Nat.bitwise` transitions with pure GMP-native `Nat` `div`/`mod` arithmetic, and index contiguous `r1`-blocks via `rowWTree` + `blockStartTree` with a kernel-verified partition invariant (`checkAllBlocks_ok`) so incompatible row-prefix blocks skip in `O(1)`.
      3. **Layer 3 (Balanced Binary `decide +kernel` Shard Dispatch)**: Split witness verification (`Check0..255`, ~245 states/shard) and symmetry verification (`Symm0..63`, ~15 rows/shard) into parallel default-heartbeat `decide +kernel` modules reassembled via depth-8 / depth-6 balanced binary dispatch.
    - **Verified Phase-27 Evidence (`ChromaticEntropyPairStrip7` / `ChromaticEntropySandwichMaster`)**:
      - `957` valid row-pairs (`915,849` table entries), `62,580` Klein-4 canonical states, `2,029,543` transitions, rational Collatz-Wielandt witness `lambda = 1191/100` (`log(11.91)/14 < 177/1000`).
      - Tightened the unconditional square-grid chromatic entropy sandwich to `(333/2500, 177/1000) = (0.1332, 0.1770)` (gap `0.0438`, `-90.1%` below Phase 8's `0.443`), passing `lake build -KwarningAsError=true` (`2,712` / `3,280` jobs) with axioms strictly `[propext, Classical.choice, Quot.sound]`.
    - **Rule**: For `>= 10^4`-state kernel-verified finite-state certificates, adopt the 3-layer sharded `NatTree` + `O(1)` block-skip + GMP-native `div`/`mod` + balanced binary `decide +kernel` architecture so every shard compiles in parallel under default heartbeats and 3-axiom discipline.

---

## 4. Foundational Kernel Cost Laws (`ADR-INV-0025`, `WAVE-13 G1`, and Official PMU Metric)

### 4.1 `ADR-INV-0025` -- `@Nat.rec` Step Accumulator (`Nat.succ`) vs Arithmetic Fuel (`Nat.add 1`) & Single-Consumer Isolation Paradox
1. **Constructor vs Primitive Dispatch**:
   - When an accumulator `k` is eliminated downstream by `@Nat.rec`, incrementing via **`Nat.succ k`** builds the constructor `Expr::App(Const("Nat.succ"), k)` directly (`0` GMP calls), allowing `@Nat.rec` to peel `succ` in O(1) iota-reduction without converting a `nat_lit` back into `Nat.succ (Nat.sub n 1)`.
   - When a counter `q` is only combined arithmetically or compared as a `nat_lit`, **`Nat.add 1 q`** folds immediately to a single unboxed `nat_lit` in C++ without building an `O(N)` chain of `Nat.succ` constructors!
2. **Single-Consumer Microbenchmark Isolation Paradox**:
   - Measuring an isolated helper `theorem bench : helper n = v := rfl` can report a synthetic `-3% .. -8%` win (e.g., returning an unforced `Nat.succ` spine or CPS closure) that turns into a **net regression** inside the real caller when the consumer forces `nat_lit` normalization or multi-use projections.
   - **Rule**: Never promote a micro-optimization from an isolated helper harness alone; always measure the **full end-to-end submission theorem** against its `twinlit` control.

### 4.2 `WAVE-13 G1` -- The Abstraction-Concrete Duality Cost Law (`1,600x..3,345x` vs `<= 1%`)
- **Measured Penalty on Hot Computation**: Parameterizing a hot kernel step over abstract functions, typeclasses (`[Semiring R]`), or record configurations (`cfg : StepConfig`) inside `@Nat.rec` inflates kernel WHNF instructions by **`1,600x .. 3,345x`** due to per-step dictionary projection, closure allocation, and blocked `nat_lit` folding.
- **Zero-Runtime-Cost Abstract Proofs**: Keeping `fastStep : Nat -> Nat -> Nat` completely monomorphic and concrete (raw `Nat.*` + inline `nat_lit`), while proving reusable mathematical lemmas over a parametric `abstractStep (f : alpha -> alpha)` in the cold proof section and bridging the concrete kernel via `theorem fast_eq_inst : fastStep = abstractStep concreteCfg := rfl`, incurs **`0` runtime WHNF overhead (`<= 1%` total file instructions)** while eliminating duplicated proof scripts!

### 4.3 Contest 3-Axiom Gate & Official Sum-of-Medians-of-Three `twinlit` PMU Protocol
1. **Strict 3-Axiom Gate (`[propext, Classical.choice, Quot.sound]`)**:
   - **Allowed Axiom Ceiling**: Transitively closed axioms for `Submission.impl_correct` must strictly satisfy:
     $$\text{Axioms}(\text{Submission.impl\_correct}) \subseteq \{\text{propext}, \text{Classical.choice}, \text{Quot.sound}\}$$
   - **Fatal Rejection Axioms**: Any presence of `Lean.ofReduceBool` (introduced by `native_decide` or `bv_decide`) or `sorryAx` (introduced by `sorry` or `admit`) causes immediate and fatal disqualification.
   - **Prohibited Tactics & Attributes on Scored/Proof Paths**:
     - `native_decide`, `decide +native`, `bv_decide` (introduce unapproved axiom `Lean.ofReduceBool`).
     - `sorry`, `admit` (introduce unapproved axiom `sorryAx`).
     - `partial`, `unsafe` (violate totality and kernel reducibility).
     - `@[implemented_by]`, `@[extern]` (compiler-trusting bypasses that invalidate kernel evaluation).
   - **Universal Correctness**: Must prove `impl_correct : ∀ n, impl n = spec n` universally; verifying sample inputs only is fatal rejection.
   - **Canonical 3-rung kernel closer**:
     ```lean
     macro "kernel_decide" : tactic =>
       `(tactic| first | rfl | decide +kernel | omega)
     ```
2. **Sum-of-Per-Slot-Medians-of-Three `real - twinlit` Metric**:
   - For each benchmark slot `i in {1..K}`, run **3 interleaved pairs** `(real_i, twinlit_i)` with `perf stat -e instructions:u`:
     ```lean
     theorem twinlit_slot_i : (impl n_i = impl n_i) /\ (ans_i = ans_i) := ⟨rfl, rfl⟩
     ```
   - Compute `delta_i = median_{r in 1..3}(real_{i,r}) - median_{r in 1..3}(twinlit_{i,r})`, and rank candidates by **`S = sum_{i=1}^K delta_i`**. Taking per-slot medians of 3 eliminates OS page-fault outliers while summing across scale slots weights asymptotic scaling faithfully.

### 4.4 Stage 2 (`v4.37.0`) Computation & Proof-Size Laws (`KERNEL-LAW-34..43`)

| Law | Mechanism | Verified Stage 2 Evidence (`perf_instructions`, `reps=3`) | Actionable Rule |
|---|---|---|---|
| `KERNEL-LAW-34` | **Doubled-Lane SWAR Packing** | `keccak256`: `123.27B -> 9.72B` (`12.670x` / `-92.11%`) | Pack 64-bit lanes into `5 x 320`-bit (or doubled-lane) GMP-aligned `Nat` words with constant-left masks (`-23`) and zero-`let` 2-step `@Nat.rec` unrolling (`-33`). |
| `KERNEL-LAW-35` | **Jacobi Kronecker Half-Squaring** | `tau`: `54.56B -> 18.09B` (`3.016x` / `-66.84%`) | Replace dense `O(n^2)` recurrences with Kronecker-packed `Nat` polynomial half-squaring using sparse identities (`Delta = q * J_3^8`). |
| `KERNEL-LAW-36` | **8x Block-CDQ & Empirical Crossover** | `bell` v4b: `23.97B -> 11.39B` (`2.104x` / `-52.47%`); `divisorsum` v4-sb vs v3: `n* ≈ 8.49e14` (`191x` above D3 max) | Use 8x unrolled Block-CDQ for dense convolutions; always verify empirical Lean-kernel crossover before promoting lower-exponent algorithms (`O(n^(1/3))` Stern-Brocot loses to flat `blk512` `O(n^(1/2))` v3 at `n <= 4.45e12`). |
| `KERNEL-LAW-37` | **Spec-Floor Closure Stripping (`proof-total-v1`)** | `shannon`: `2.08B -> 275.9M` (`7.53x`); `bft`: `7.74B -> 2.36B` (`3.28x`) | On `lean4export` replay-scored proofs, eliminate `omega`/`lia`/`grind`, equation-compiler `_f`/`match_1_*` helpers, and heavy `Finset` combinators in favor of direct `Nat.rec`/`Or.elim`/`Eq.ndrec` and domain-specialized `countFin`. |
| `KERNEL-LAW-38` | **Unique-Contribution Closure Profiling** | `ggm` v4: `-1.274B` / `-672` consts (`304/312` `Lean.Grind` shared via `Spec`); `shamir-bgw`: `94%` `Spec` floor | Diff `sub.ndjson` vs `spec.ndjson` first to separate Spec-locked shared closures from truly unique removable constants before slimming Mathlib/Cslib proofs. |
| `KERNEL-LAW-39` | **Parameterized Loop-Unrolling `C`-Reduction** | `keccak256` v5: `C` `118.85B -> 39.58B` (`-66.70%`), holding `T = 8.44B` (`14.605x`) | Parameterize unrolled loop-step lemmas over `(f : Nat -> Nat)` (e.g., `iterLoop2`) so `rfl` checks against a free function rather than unfolding concrete step bodies at elaboration/replay time. |
| `KERNEL-LAW-40` | **Adaptive Cubic/Quartic GMP SWAR Polynomials** | `divisorsum` v4->v6: `35.18B -> 6.87B` (`5.676x` / `-82.38%` vs `39.01B`, `C = 17.59B`) | Evaluate multi-term arithmetic sums over `B = 256..4096` blocks via 4-tier adaptive cubic/quartic SWAR-packed GMP `Nat` polynomials with `Bool.casesOn` guards and runtime binary-doubling `buildPolys`. |
| `KERNEL-LAW-41` | **Carry-Free Certified Narrow-Slot Kronecker** | `tau` v7: `12.18B -> 9.85B` (`5.537x` vs `54.56B`, `C = 41.39B`) | Certify zero inter-slot carries via one `Nat.land a4s highMask = 0` check + strong induction (`swar_nocarry_cert`), shrinking Kronecker slot width (`s = 90 -> 74`) across all GMP multiplies. |
| `KERNEL-LAW-42` | **Even/Odd 2-Mul Parity Split Across GMP FFT Cliffs** | `tau` v8: `9.85B -> 7.37B` (`1.337x` / `-25.22%` vs v7; `7.404x` / `-86.49%` vs `54.56B`, `C = 46.71B`) | Split Kronecker dot-products into even/odd parity (`finishDotEvenOdd`) with 2-step SWAR (`s = 64`), crossing GMP FFT limb cliffs while keeping compile cost `C < 50B`. |
| `KERNEL-LAW-43` | **Joint Minimal-Cut Multi-File Topology Elimination** | MPC/OT proof-replay benchmarks: `42.90B -> 41.41B` (`1.036x` / `-3.47%` / `-1.489B`, `-3.15 MB`, `736` consts); `113.75B -> 112.38B` (`1.012x` / `-1.20%` / `-1.363B`, `-2.98 MB`) | Cut shared topology/measure closures (`uniformOfFintype_map_const_fiber`, `IsClosedEmbedding`) simultaneously across all consuming proof modules (e.g., synthetic `ModuleA` + `ModuleB`) so the shared DAG node drops from `lean4export`. |

> **Fused-CPS Intermediate Chunk Elimination (`-25.92%` WHNF Reduction)**: When a recursive divide-and-conquer or block-accumulation kernel materializes intermediate chunk structures (e.g., `Prod`, `Array`, or wrapper records) only to consume them immediately in the parent step, fuse the producer into continuation-passing style (`k : A -> B -> ... -> R`) so intermediate chunk constructors are never allocated or projected during kernel WHNF reduction (`-25.92%` scored instruction reduction on recursive polynomial/convolution benchmarks).

> **Carry-Free Grouped `Nat.mul` Lane-Permutation (`-36.78%` WHNF Reduction)**: When permuting and rotating many bitfields packed into a single multi-word `Nat`, per-lane shift-mask-add chains incur high Lean 4 kernel WHNF dispatch overhead per primitive call. Partition the lanes into the minimum number of carry-free groups (non-overlapping shifted products under one shared word-aligned output offset), fuse any lane-duplication factor directly into each group's constant multiplier `CM_g`, and evaluate `Nat.shiftRight (sum_g (Nat.land OM_g (Nat.mul CM_g (Nat.land IN_g t)))) offset` (`-36.78%` scored instruction reduction on multi-lane bit-permutation benchmarks; keep `Nat.add` over `Nat.lor` when combining disjoint masked groups, and avoid `Nat.casesOn` forcing on pointer-shared intermediates so `m_whnf_cache` hits are preserved).

> **Unified Single-Tree Signed Pair Construction & Unmasked SWAR Checks (`-50.35%` Build Cost, `-4.40%` `T`)**: When constructing a packed multi-million-bit signed polynomial (`a_pos - a_neg`) by summing two separate binary trees and masking/shifting at the root, pair consecutive opposite-sign terms `(2j - 1, 2j)` whose combined value is strictly positive and bit-disjoint so a single binary tree builds the difference directly (`-50.35%` construction cost). Pair this with dropping redundant root `Nat.land mask` calls whenever the downstream SWAR overflow/carry mask `hiMask < 2^W` already clears upper bits, and merging parity lane-sums into a single `Nat.mod` (`-4.40%` scored `T` on Kronecker polynomial benchmarks).
> **State Row-Permutation for Constant-Multiplier Limb Reduction (`-33.3%` GMP Limb-Muls, `-5.32%` `T` / `-14.76%` `C`)**: When a packed 2D lane state has round operations that are invariant under row permutations, choose the physical row ordering that minimizes the global shift offset and bit-span of every grouped `Nat.mul` constant multiplier `CM_g` and output mask `OM_g` (and inline the per-round helper definitions behind a single `rfl` bridge lemma). On multi-limb bit-permutation benchmarks, dropping the global shift by 512 bits (`-8` GMP limbs) cuts GMP `mpn_mul` limb-multiplications by `-33.3%`, reducing scored WHNF instructions `T` by `-5.32%` and verification cost `C` by `-14.76%` with zero extra kernel primitives.

> **GMP FFT-Cliff Bit-Width / Limb Alignment & Call-Site Inlining (`-20.75%` Large-Limb Case, `-2.94%` WHNF)**: Tightening a proven arithmetic bound (e.g., quarter-circle `L^1` vs square bound) to shave `1` bit per Kronecker slot can push a multi-hundred-thousand-limb `Nat.mul` operand just below a GMP `3 * 2^k` FFT threshold (e.g., `98,304` limbs, `-20.75%` on large-limb cases) while aligning the top-scale slot width `s` to a 64-bit limb boundary (`63 -> 64`) avoids unaligned-limb regressions (`+97.6M`). Complementarily, inlining small non-recursive helper call sites in hot kernel loops eliminates delta-unfolding dispatch overhead (`-2.94%` scored WHNF reduction on recursive/packed benchmarks).

> **Binary-Tree Chunked Middle-Dot with L1/L2-Resident Leaves & Hoisted Mask (`-7.59%` `T`, `-6.77%` `C`)**: When extracting a single middle coefficient `[X^(H-1)](L * U)` from a ~200K-limb Kronecker polynomial product, two full-width GMP FFT multiplications run out-of-cache (`O(M log M)`). Instead, recursively split `[X^(H-1)]((L0 + X^h1 L1)(U0 + X^h2 U1)) = [X^(h1-1)](L0 * U1) + [X^(h2-1)](L1 * U0)` down to `cut ~ 1500` slots so leaves become L1/L2-resident Toom-Cook multiplications (`O(M log(M/128))`), hoist the single `mask` allocation above the recursion (avoiding per-leaf mask rebuilds, `+392.3M` negative), and accumulate leaf sums via unpacked CPS (`-7.59%` scored `T`, `-6.77%` `C`).

> **Even-`N` Pre-Shift Trim & Deferred `Nat.mod` (`-1.53%` `T`, `-6.9 MB` RSS)**: When computing `(ll + (lu <<< sh)) &&& mask` for an even-slot Kronecker squaring where `mask` discards the top `H` slots of `lu`, mask `Nat.land Bmask lu` *before* `Nat.shiftLeft` (shrinking both the shift and add temporaries by `33%`, `-6.9 MB` RSS), fold the root shift/constant into the smaller left subtree of a binary builder, and defer per-leaf `Nat.mod` reductions across chunked dot-product trees to a single `Nat.mod` at the top-level continuation via `Nat.ModEq` congruence (`-1.53%` scored `T`).

> **Hoisted Power-of-2 Mask-Tree for Chunked Dot-Products (`254 -> 8` Masks, `-4.47%` `T` / `-15.02%` `C`)**: When recursively splitting a chunked Kronecker middle-dot tree of odd length `H`, asymmetric splits (`h1 != h2`) force rebuilding two masks at every internal node (`254` allocations). Instead, pad `H` to `Hpad = leafH * 2^depth` (even `leafH`), precompute only `depth` shared masks once (`buildMasks`, `254 -> 8` masks, `14x` fewer mask limbs), halve the shift via `sh >>> 1`, use branchless even-length leaves (`leafDotEven`, shifting `cut` down to `1000` inside L1-resident Toom-Cook), and share one unified congruence proof (`-4.47%` scored `T`, `-15.02%` `C`).
> **Half-Width Even/Odd Split (`s1 = s/2`) Below GMP FFT Cliffs (`-4.29%` Large-Limb Case, `-12.6 MB` RSS)**: When a length-`N` (`N = 2H`) Kronecker quartic squaring `Q(X)^4` exceeds a `98,304`-limb GMP `3 * 2^k` FFT cliff at slot width `s` (`64` bits) while `Q(X)^2` coefficients fit in `s1 = s / 2` (`32` bits), compute `Q(X)^2` unmasked at `s1` (half the limb count, below the cliff), extract even/odd halves `(E, O)` already packed at `s`-bit stride in 2 bitops (`&&& maskEven1` and `>>> s1 &&& maskEven1`), and evaluate `(E^2, O^2, (E + O)^2)` at length `H` via trimmed squaring — keeping all 8 large multiplications below the FFT cliff (`-4.29%` on large-limb case, `-2.15%` total `T`, `-12.6 MB` RSS).

> **Tier-Threshold Gating (`qThr`) in Multi-Tier SWAR Kernels (`-2.15%` `T`)**: In multi-tier adaptive SWAR block loops, gate the widest top tier (e.g., `B = 8192`, `778K`-bit polynomials) behind a calibrated step-count threshold (`qAll > 3000`); when `qAll <= 3000`, the top tier executes too few iterations to amortize its polynomial-table build overhead (`-2.15%` total `T`, `-5.34%` on mid-scale inputs).
> **Negative Law -- Scalar `Nat.div` vs 2-Op Barrett Reciprocal (`paired_min_net` `+1.0365%`)**: Lean kernel WHNF evaluates scalar `Nat.div` by a small constant in 1 C primitive (`nat_div`). Replacing scalar `Nat.div` with a 2-op Barrett reciprocal (`Nat.mul` + `Nat.shiftRight`) regresses scored kernel reduction (`+1.0365%` on `paired_min_net`) unless `Nat.div` operates on large multi-limb divisors where GMP division outcosts multiplication plus shift.

### 4.5 Hex-Series Kernel & Packed-Arithmetic Laws (`KERNEL-LAW-44..48`)

| Law | Mechanism | Source Modules / Invariants | Actionable Rule |
|---|---|---|---|
| `KERNEL-LAW-44` | **Kronecker-Packed GMP Dot Products** | `HexMatrix.Packed` (`packRow`, `packCol`, `packRevAux`, `slot`, `dotPacked`, `packSignedCut`, `packSignedCol`, `dotIntPacked`, `allAbsLt`), `HexBareiss.Kernel` (`triangularCheckPacked`); bound `r * k^2 < 2^W` | Pack length-`r` `Nat` rows as `sum a_k * 2^(W*k)` and reverse-pack columns (cut/zero-padded to `r` entries) so kernel dot products collapse to 1 GMP `Nat.mul` + `Nat.shiftRight` + `Nat.land` (`slot` `r - 1`). For signed rows, split into `(pos, neg)` parts and combine 4 packed products (`dotIntPacked`), guarded by `allAbsLt` / `allAbsLtRows` ensuring `r * k^2 < 2^W`. |
| `KERNEL-LAW-45` | **Direct `Nat.rec`/`List.rec` Drivers + `@[csimp]`/`@[implemented_by]` Twins** | `HexBasic.Kernel` (`iterUp`/`iterUpImpl`, `fuelRec`/`fuelRecImpl`, `scoped simp` lemmas `land_eq`, `add_eq`, `cond_beq`, ...), `HexMatrix.Packed.dotNat` (`dotNatImpl`, `dotNat_eq_impl`), `dotInt` | Avoid `brecOn` `below` tuples, `List.range` allocation, and typeclass unfolding on kernel paths by spelling ops with raw `Nat.add`/`Nat.land`/`Nat.beq`/`cond`, driving loops with `Nat.rec` (`iterUp`/`fuelRec`), and defining list folds as `noncomputable List.rec` paired with `@[csimp]` equation-form compiled twins (`dotNat_eq_impl`). Restore notation in proofs via `scoped simp` (`open Hex.Kernel`). *(Note: keep `@[implemented_by]` off strict scored contest paths; `@[csimp]` provides a kernel-checked equality bridge.)* |
| `KERNEL-LAW-46` | **Two-Word Delayed-Reduction Barrett Accumulator** | `HexArith.Barrett.Accumulator` (`toNat_barrettReduce_mod`, `barrettReduce_lt_mod`, `accVal`, `accAddWord`, `accAddWord_eq_inline`, `barrettWindow := 2^12`, `accStep`), `HexBerlekamp.DelayedKernel` (`delayedDot`, `delayedDotLoop`, `delayedDotRun`, `delayedDotImpl`) | Rely on full-range `< 2^64` `barrettReduce` correctness (not just `< p^2`), keep the two-word (`128`-bit) accumulator as unboxed scalar `(lo, hi : UInt64)` arguments in tail-recursive loops (no boxed tuples or `List.finRange` allocation), inline carry propagation as branchless `hi + (if lo + q < lo then 1 else 0)` (avoiding `UInt64.addCarry` extern calls), and dispatch to the count-free fast path (`delayedDotRun`) when `m < barrettWindow`. |
| `KERNEL-LAW-47` | **Tagged-Immediate `UInt32` Packing + Hoisted RC-Unique Row Mutation** | `HexBerlekamp.PackedKernel` (`mulMod`, `addMod`, `negMod`, `rowScale`, `rowAddFrom`, `rowAdd`, `fixedSpaceKernelVectors_eq_packed`); `ZMod64.Bounds` (`p < 2^31`) | For small-modulus buffers (`p < 2^31`, so sums fit in `UInt32` and products fit in `UInt64`), store entries as `UInt32` (`lean_box_uint32` tagged immediate on 64-bit Lean, zero heap boxing). Hoist a freshly materialized `Matrix.getRow A pivotRow` once per column/pivot so `rowAddFrom`'s `Matrix.modifyEntries` avoids holding a borrow on `A`'s buffer and mutates in place at `RC = 1`. Bridge via `@[csimp]` so proofs stay over ordinary matrices. |
| `KERNEL-LAW-48` | **`Lean.RArray` + Raw `Nat.*` + Declaration-Chunked Certificates + `noncomputable def` Large Literals** | `hex-dev-full/reports/20260928-perm-group-kernel-replay-sizing.md` (Lean `v4.34.1` sizing: `M11`, `HS`, `Co3`; prototype variant F vs B/D/E) | Pack permutations/lookup tables into `Nat` and index transversals via `Lean.RArray` with **raw `Nat.*` spellings** (`Nat.land`, `Nat.shiftRight`, `Nat.shiftLeft`, `Nat.lor`, `Nat.mul`): `M11` classical generators drop `28.3s / 5.8 GB -> 0.14s / 0.28 GB` (`200x` faster, `20x` less RAM). **Regression trap:** `Lean.RArray` + operator spellings (`&&&`, `>>>`, `|||`) is *slower* than `List` (`HS`: `53.7s` vs `30.9s`, cause uninvestigated), whereas `Lean.RArray` + raw `Nat.*` wins (`HS`: `10.2s` vs `13.9s`; `Co3`: `114s` vs `173s`). Chunk large certificates into bounded declarations (e.g., 256 Schreier items/decl + 1 decl/level for `Co3`: `<8.6s` largest decl, `114s` total, `5.0 GB` peak vs single-decl timeout at `107s / 19.8 GB`) so peak RAM tracks per-declaration work. Place large `List Nat` literals (`>= 256` elems; 276-entry observed) in `noncomputable def` to avoid `maximum recursion depth` in codegen while preserving kernel elaboration/checking. |

> **Linear Container Discipline (`KERNEL-LAW-47`):** Prefer `Vector.swap`, `Vector.modify`, and `Vector.map` over separate `getElem` + `set` calls when updating fixed-size linear buffers. Holding a borrowed element alongside a `set` can bump the backing array's refcount above `1` and trigger a full buffer copy, whereas the combined operations preserve unique-RC in-place mutation.

> **Exact Division GMP Fast Path (`Nat.divExact` / `Int.divExact`):** When exact divisibility is proved, prefer stdlib `Nat.divExact` / `Int.divExact` over regular `Nat.div` / `Int.div`. Both lower to GMP's `mpz_divexact` fast path and avoid full quotient-remainder work (`hex-dev-full/SPEC/lean4-stdlib-inventory.md`, Lean 4 v4.28.0 stdlib inventory).

> **Compiled `Int.sign` GMP Magnitude-Copy Avoidance (`HexRealRoots.Sign` / `@[csimp]`):** In the pinned Lean toolchain, `Int.sign`'s constructor-based implementation copies positive multiprecision integers when converting their magnitude to `Nat`. Define `@[expose] def Hex.Int.signImpl (z : Int) : Int := if z < 0 then -1 else if z = 0 then 0 else 1` (zero comparisons inspect sign and size without copying multiprecision magnitudes), prove `Hex.Int.signImpl_eq : signImpl = Int.sign`, and register `@[csimp] theorem Hex.Int.sign_eq_signImpl : @Int.sign = @signImpl := signImpl_eq.symm` (ordinary-kernel axioms `[propext, Quot.sound]`). Logical `Int.sign` and all witness/correspondence statements remain unchanged, while subsequently compiled importing modules route `Int.sign` through `Hex.Int.signImpl`. Because value equality (`#guard`) alone cannot detect a missing compiler registration, add a `run_cmd` check inspecting `Lean.Compiler.CSimp.ext.getState` to verify `` `Int.sign `` maps to `` `Hex.Int.signImpl ``, and test immediate and multiprecision boundaries (`±2^31`, `±2^62`, `±2^4096`). This does not replace generic supplied sign oracles or claim an end-to-end bound.

> **C-IR `@[csimp]` Verification Gate (`hex-dev-full/scripts/ci/check_rank_compiler.py`):** A source-level import check cannot detect silent changes in `@[csimp]` compiler-replacement visibility. Even when an umbrella module imports `ReduceImpl`, a visibility drop lets the slow reference reducer survive inside compiled entry points with identical value semantics. After `lake build`, inspect the emitted `.lake/build/ir/*.c` files directly: verify `HexRank/Produce.c` matches `=\s*\w+_rowReduceWith(Impl)?(?:___\w+)?\(` with `len(calls) >= 3` and zero non-`Impl` hits, and verify `HexRank/Polynomial.c` `LEAN_EXPORT` caller bodies (`checkRankPoly` -> `lowerCheckImpl`, `rowCheck` -> `dotImpl`, sliced up to the next `\nLEAN_EXPORT `) satisfy `calls == ['Impl']`. Generalize this check to assert `ref_calls == 0` and `impl_calls >= min_impl_calls` for every performance-critical `@[csimp]` pair.

> **Scoped `List` Kernel Shim + `@[csimp]` Back-Redirect (`HexBasic/ArrayDecEq.lean`, `HexBasic/OfFn.lean`):** Under Lean's module system, three exposure gaps stall downstream `decide`/`rfl` when an exposed core definition delegates to an unexposed auxiliary: `Array.instDecidableEq` calls `Array.instDecidableEqImpl`, derived `DecidableEq` (including `Vector`'s) calls generated `decEq`, and `Array.ofFn` / `Array.map` / `Array.zipWith` call unexposed `ofFn.go`, `map`'s loop, and well-founded `zipWithMAux` (`Vector.ofFn`/`Vector.map` inherit the stall). Inside `namespace Hex`, route replacements through fully exposed `List` operations so only the kernel pays the `List` path: (1) `scoped instance (priority := 1100) instDecidableEqArray` and `instDecidableEqVector` compare `toList` via `decEq`, scoped so they activate only under `namespace Hex` or `open scoped Hex` (forgetting yields a loud stuck `decide`, never leaking downstream); (2) `@[expose]` defs `Array.ofFn'`, `Vector.ofFn'`, `Array.map'`, `Vector.map'`, and `Array.zipWith'` wrap `List.ofFn`/`List.map`/`List.zipWith` + `.toArray` alongside `@[simp]` equality and `size`/`getElem`/`toArray` compatibility lemmas. Because `Array.toList` is `O(n)` with full list allocation (no early exit, no capacity pre-allocation or in-place unique update), pair every shim with a `@[csimp]` back-redirect to `_root_.Array.*` / `_root_.Vector.*` (using `funext ...; exact Subsingleton.elim _ _` for `DecidableEq`, and the `@[simp]` equality lemmas for `ofFn'`/`map'`/`zipWith'`). **Removal trigger:** delete these shims and redirects once the pinned toolchain reaches Lean `v4.35.0-rc1`, which fixes `Array` equality (`lean4#14270`), `Vector` equality (`lean4#14988`), `Array.ofFn`/`Vector.ofFn` (`lean4#14989`), `Array.map`/`Vector.map` (`lean4#14996`), and `Array.zipWith` (`lean4#15078`).

> **Fuel-Bounded Structural Sort + `@[csimp]` Back-Redirect (`hex-dev-full/HexBasic/Sort.lean`):** Core's `List.mergeSort` stalls inside `decide +kernel` because of well-founded recursion and unexposed internals (`Init.Data.List.Sort.Basic`). In an `@[expose] public section` inside `namespace Hex.List` (using `import all Init.Data.List.Sort.Basic`), define a kernel-reducible `Hex.List.merge` (with `merge_eq : merge le xs ys = xs.merge ys le`) and structural `Hex.List.sort (xs : List α) (le : α → α → Bool) := sort.go le xs.length xs`, where `sort.go` recurses structurally on `fuel : Nat` initialized to `xs.length` (splitting `x :: y :: xs` at `half := (all.length + 1) / 2`). Prove `go_eq` under `xs.length ≤ fuel` and `@[simp] theorem sort_eq (le : α → α → Bool) (xs : List α) : sort xs le = xs.mergeSort le`, then register `@[csimp] theorem sort_eq_mergeSort : @sort = @List.mergeSort` so compiled code redirects straight back to core's `_root_.List.mergeSort`.

> **Range-Invariant Canonicalization Removal (`hex-dev-full/HexHensel/SPEC/hex-hensel.md`):** `ZPoly.Canonical f m` asserts `0 <= coeff < m` for every coefficient of `f`—the exact hypothesis under which `reduceModPow` is the identity, licensing *removal* of a canonicalization rather than merely reordering one. Because every field of a quadratic Hensel step is produced by `addModSquare` or `subModSquare` (ending in `reduceModSquare _ m`), and the word path's `ofWP` readback lands in `[0, m^2)` and agrees with the bignum path, a step at working modulus `m` returns canonical data modulo `m^2`. In exact-exponent recursion from `p^ceil(k/2)` to `p^k`, **even `k`** squares directly to `p^k` so `reduceModPow` can be skipped, whereas **odd `k`** overshoots to `p^(k+1)` and still requires the descent reduction; both factor-only last-step outputs preserve the invariant, so only the multifactor root leaf still reduces. Pair every removal with a `@[csimp]` twin over the unchanged specification function so proofs stay on one reference algorithm while compiled code executes the reduced path.

> **`by decide` Default Proof Fields + `O(n)` Scatter-Inverse Checked Constructor `@[csimp]` (`hex-dev-full/HexPermGroup/SPEC/hex-perm-group.md`):** Give invariant proof fields on literal-constructed structures `:= by decide` defaults (e.g., both proof fields of `Hex.Perm n` over `Vector (Fin n) n`) so callers write `Perm.mk #v[1, 2, 0]` or `{ vec := #v[1, 2, 0] }` with no proof terms; `decide` closes concrete sizes with a self-contained term rather than lifting an auxiliary `omega` theorem into the root namespace when used at command scope. Validate raw image arrays strictly: exact length `n`, every entry `< n`, and distinct entries—never silently reducing out-of-range indices modulo `n` or inferring degree from the largest moved point. Compile checked construction in `O(n)` time and `O(n)` auxiliary storage by scattering a candidate inverse array and verifying both inverse identities; prove equality with the duplicate-free, complete-array specification so the `@[csimp]` compiler replacement preserves rejection as well as acceptance.

> **Proof-Erasure FFI ABI & `@&` Borrowed Extern Args (`HexArith.Montgomery.Redc` / `HexArith/ffi/wide_arith.c`, non-scored native runtime):** When a hot `@[extern]` consumes a proof-carrying runtime context `structure` (like `MontCtx (p : UInt64)` carrying `p_odd`, `p'`, `p'_eq`, `r2`, `r2_eq`), Lean erases every `Prop` field before codegen, shifting surviving data fields to runtime constructor indices `0, 1, ...` (scalar `UInt64` fields `p'` and `r2` sit at byte offsets `0` and `8` via `lean_ctor_get_uint64(ctx, 0)` and `lean_ctor_get_uint64(ctx, 8)`). Annotate hot read-only context parameters with `@&` (e.g., `(ctx : @& MontCtx p)`) so the C ABI passes `b_lean_obj_arg` (borrowed) and eliminates RC inc/dec traffic on every call, while the Lean body stays intact as the proof spec. Any change to data-bearing fields MUST be mirrored in the C accessors and native cross-checks. *(Keep `@[extern]` strictly off scored kernel-replay paths.)*

---

## 5. Proof-Carrying Hardware Codegen & Systems Substrates

When extracting verified Lean 4 kernels (`BitVec w`, bounded SWAR `Nat`, or discrete state machines) into production systems code (see [`Template_ProofCarryingCodegen.md`](../../templates/core/Template_ProofCarryingCodegen.md) and [`Template_ProofCarryingCodegen.lean`](../../templates/core/examples/Template_ProofCarryingCodegen.lean)):

### 5.1 `PolyBitOp` Multi-Target Hardware Lowering
Restrict inner bit-parallel kernels to the algebraically verified `PolyBitOp` fragment (`xor`, `and`, `or`, `not`, `shl`, `lshr`, `rotl`, `popcnt`, `clz`, `lane_shuffle`) proven equal to the mathematical specification in Lean, then lower 1-to-1 across four hardware targets:
1. **MLIR Dialect Pipeline**: `arith` + `math.ctpop` + `affine.for` / `memref` + `gpu.shuffle xor` for warp reductions.
2. **NVIDIA Ada Lovelace (`sm_89`) CUDA / PTX**: `lop3.b32` (3-input truth-table fusion in 1 cycle for ANF rules!), `popc.b64`, `shfl.sync.bfly.b32` warp butterfly reductions, `cp.async.cg.shared.global` L2-bypassing 16B stages, and `mma.sync.aligned.m16n8k16` Tensor Core bit/int8 contractions.
3. **Rust SIMD (`#[repr(C, align(64))]`)**: Cache-line-aligned lane blocks lowered to `core::arch::x86_64` AVX2 (`_mm256_xor_si256`, `_mm256_shuffle_epi8` nibble popcount) and AVX-512 `VPOPCNTDQ` / `VPTERNLOGD`.
4. **Freestanding C++20 (`-fno-exceptions -fno-rtti`)**: `constexpr` `std::uint64_t` / `std::popcount` / `std::rotl` templates with static layout assertions (`static_assert(sizeof(State) == 64)`).

### 5.2 Exact-vs-Packed Arithmetic Lowering Boundary (`N01..N12` Conformance)
Lean `Nat` and `Int` have **unbounded precision**, whereas hardware `u64`/`i64`/SIMD lanes wrap or UB on overflow! Every extracted arithmetic operator must declare one of three verified lowering contracts:
1. **`exact` (`GMP` / Rust `rug::Integer`)**: Mandatory when intermediate limbs can exceed 64 bits unconditionally.
2. **`checked-small -> NeedsWide`**: Fast-path unboxed `i64`/`u64` (`checked_add`, `checked_mul`, limb-bound guard `x < (1 << 62)`) that returns `Err(NeedsWide)` (or branches to `exact` scratch replay in **`auto`** mode) on boundary overflow -- proven sound in Lean via bounded-width bridge theorems!
3. **Aliasing & Scratch Discipline**:
   - **Operand Snapshotting**: When destination and source buffers may alias (`out_ptr == lhs_ptr`), snapshot scalar/limb inputs before mutating `out` so multi-limb carry loops never clobber live operands.
   - **Scoped Scratch Temporaries**: Pre-allocate thread-local GMP/`rug` scratch pools outside loops rather than heap-allocating per step.
   - **Differential Gate (`N01..N12`)**: Validate native binaries against Lean `#eval` golden vectors across 12 boundary classes (`0`, `1`, `2^63 - 1`, `2^63`, `2^64 - 1`, `2^64`, multi-limb carry chains, negative zero/truncation, aliased in-place buffers, and `NeedsWide` promotion).

### 5.3 Zero-Copy Memory, Cache-Line, and I/O Substrates
1. **128-Byte Cache-Line Isolation (`alignas(128)` / `#[repr(C, align(128))]`)**:
   - On AMD Zen 3/4/5 and modern x86_64, the L2 adjacent-line streamer prefetches **128-byte pairs** (`2 x 64 B`). Separating producer `head` and consumer `tail` indices in wait-free SPSC ring buffers by `128 B` eliminates false-sharing coherence invalidations across CCX/NUMA domains.
2. **128-Byte `.leangrph` CSR `mmap` Header**:
   - Binary proof/state graphs use a fixed `128 B` header (`64 B` magic + schema version + node/edge/offset counts + `64 B` SHA-256 payload digest) followed by `64 B`-aligned Compressed Sparse Row (`row_offsets : u64[]`, `col_indices : u32[]`) arrays mapped zero-copy via `MAP_SHARED | MAP_POPULATE`.
3. **Linux `io_uring` + `2 MB` `HugeTLB` Direct DMA**:
   - Pre-register `O_DIRECT` `2 MB` `MAP_HUGETLB` fixed buffers (`IORING_REGISTER_BUFFERS`) aligned to NVMe 4096B logical sectors to eliminate page-cache copies and TLB shootdowns during high-throughput trace/certificate streaming.
