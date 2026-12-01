# LeanKernelKit (`proof-skills/packages/lean-kernel-kit`)

Core-only Lean 4 kernel-reduction building blocks (zero Mathlib dependency, zero `sorry`, zero `grind`, zero custom axioms), co-located with `packages/altproof/` per `G-03`.

## Modules

- `LeanKernelKit.BitwiseSWAR`: unboxed `< 2^62` two-lane 31-bit SWAR packing (`pack2`, `unpackLo`, `unpackHi`) with `pack2_lt_bound`.
- `LeanKernelKit.CPSBranch`: defunctionalized CPS branch combinators (`cpsCond`, `cpsCond2`) with exact branching equivalence lemmas.
- `LeanKernelKit.DynamicSieve`: mod-30 wheel sieve predicate (`coprime30`) and periodicity theorem `coprime30_period`.

## Dual-Toolchain Matrix Verification (`v4.33.1` & `v4.34.1`)

```bash
bash packages/lean-kernel-kit/scripts/check-toolchain-matrix.sh
```
