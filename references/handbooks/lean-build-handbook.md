---
name: lean-build-handbook
description: Reference handbook for @lean-build.
extracted_from: skills/lean-build/SKILL.md
---

## Quick-Lookup Indexing Tables (`mathcomp-skills` Three-Entry-Point Pattern)

### Table 1: Goal-Shape-First (`templates` Entry Point)

| Goal / Term Shape | Primary Tactic / Pattern | Canonical Recipe / Notes |
| :--- | :--- | :--- |
| Single edited module `Foo/Bar.lean` | `lake build Foo.Bar` or `lake env lean Foo/Bar.lean` | Compile narrowest target first before full `lake build` |
| Fresh clone of Mathlib-dependent project | `lake exe cache get` -> `lake build` | Never compile Mathlib from source on CI/workstations |
| Library with tactic-time search (`Kernel.certify` / Schreier-Sims) | `precompileModules = true` in `lakefile` | Runs natively during elaboration (`46x`: `S_54` `65s -> 1.4s`, `J_1` timeout -> `28s`) |
| Release / FFI / `precompileModules` verification | Staged downstream consumer link check (`consumer_check.py`) | Fresh project with `path = "../<name>"` building umbrellas, `test_modules`, `Examples/*.lean`, and native FFI exe |
| CI Mathlib cache step after `lake exe cache get` | Cache-floor gate (`check_no_mathlib_rebuild.sh`) | Count `find .lake -type f -name '*.olean' -path '*/Mathlib/*'` and fail closed if `< 4000` |
| Publish-out mirror manifest & `precompileModules` audit | Manifest integrity gate (`check_released_manifest.py`) | Reject retired dev-instrument keys and `keep_paths` in `UNPUBLISHED_TREES`; derive `precompile_modules` from `lakefile.lean`; require `@[extern]` or `reports/` measurement + SPEC citation |

### Table 2: Intent-First (`phrasebook` Entry Point)

| User / Engineer Intent | Recommended Tool / Idiom | Actionable Recipe |
| :--- | :--- | :--- |
| Inspect live errors without spawning duplicate `lake serve` | `lean_diagnostics` via `lean-serve-broker` | Attach to singleton broker (`CONV-LEAN-SERVE-SINGLETON`) |
| Recover from stale `.olean` hash mismatch | `lake build <Target>` (or `lake clean` as last resort) | Rebuild upstream `.Defs` module first |
| Speed up slow tactic elaboration running compiled Lean helpers | `precompileModules = true` + `lake build`/`lake lean` | Native shared library replaces interpreter (one-time link cost per downstream user) |
| Catch broken downstream link args, FFI targets, or umbrella exports | Fresh staged consumer (`consumer_check.py`) | Rewrite Hex deps to `../<name>`, drop Hex entries from `lake-manifest.json`, build closure + native exe |
| Fail fast if Mathlib cache is empty or partial in CI | `check_no_mathlib_rebuild.sh` after `lake exe cache get` | Exit `1` if `*/Mathlib/*.olean` count `< 4000` (vs ~6000 at v4.30); dump sample paths & `.lake` `build` dirs |
| Prevent unpublished leaks or unjustified `precompileModules` in release mirrors | `check_released_manifest.py` against `lakefile.lean` | Reject retired dev-instrument keys and `keep_paths` widening into `UNPUBLISHED_TREES`, derive `precompile_modules` instead of duplicating in YAML, and demand `@[extern]` or `reports/` + SPEC citation |

### Table 3: Error / Bottleneck-First (`errors` Entry Point)

| Symptom / Error / Bottleneck | Root Cause | Remediating Fix |
| :--- | :--- | :--- |
| `object file ... of module ... does not exist` | Edited upstream dependency not yet rebuilt | Run `lake build <UpstreamModule>` |
| Multiple `lean --server` processes exhausting RAM | Direct `lake serve` spawned outside broker | Stop stray servers via `lean-serve-broker stop` |
| Tactic elaboration times out or hits `maxHeartbeats` in pure Lean search | Helper library runs in interpreter without shared library | Enable `precompileModules = true` and verify shared libs load under `lake build`/`lake lean` |
| Release builds locally but fails for external consumers or FFI links | Workspace root/cache masks missing link args, exports, or `precompileModules` | Run fresh staged consumer check (`STAGE/consumer` + `STAGE/helper-consumer`) linking a native exe |
| CI silently rebuilds Mathlib from source (24-hour queue) | `lake exe cache get` left `.lake/` empty or partially populated | Gate with `check_no_mathlib_rebuild.sh`: fail closed when `find .lake -type f -name '*.olean' -path '*/Mathlib/*'` count `< 4000` |
| Release mirror leaks unpublished files, drifts on YAML `precompile_modules`, or ships unjustified `precompileModules` | Retired dev-instrument keys, widened `keep_paths`, duplicated YAML list, or undocumented `precompileModules` | Run `hex-dev-full/scripts/release/check_released_manifest.py`: block retired keys and `UNPUBLISHED_TREES`, derive `precompile_modules` from `lakefile.lean`, and require `@[extern]` or `reports/` measurement + SPEC citation |

---

# lean-build

> Agnostic Lake-build contract for any Lake-managed repository (`lakefile.lean`
> or `lakefile.toml`). Replaces the legacy Mathlib-only `lean-build` slug,
> with general Lake conventions, offline `.ilean` indexing, and generated C99
> inspection.

## Routing

- **USE FOR:** running `lake env lean`, `lake build <Module>`, `lake exe cache get`, `lake clean`, `lake exe runLinter`, `lake update <dep>` -- including
  merge-conflict resolution, targeted module iteration, offline `.ilean` inspection, inspecting generated C99 in `.lake/build/ir/`, binary `.olean` kernel
  verification, and CI-quality local checks.
- **DO NOT USE FOR:** bisecting a Lean version-pin regression (use `@lean-bisect`); minimising a build failure to a self-contained MWE (use `@lean-mwe`);
  repairing or installing the Lean toolchain itself (use `@lean-setup`); fixing the underlying proof error that the build surfaces (use `@lean-proof`).
- **TRIGGERS:** build, lake, lake env lean, lake exe cache get, stale artifacts, lake clean, "build is slow", "CI failed locally", ilean, CI prep.

## Workflow

1. **Pick scope** -- single-file (`lake env lean MyFile.lean`), targeted module (`lake build <Module>.Foo.Bar -q --log-level=info`), or full suite (only
   when broad / pre-CI). Default to targeted iteration to save compute and tokens.
2. **Fetch cache** -- for Mathlib-dependent projects, run `lake exe cache get` (or `lake exe cache get!` if cache appears corrupt). For non-Mathlib
   projects, skip this step (no shared cache).
3. **Build + parse** -- run with `-q --log-level=info`. Address errors in strict priority order: syntax errors -> type errors -> unsolved goals -> linters.
4. **Leverage build artifacts**:
   - **`.ilean` files** (`.lake/build/lib/**/*.ilean`): parse directly for zero-latency symbol definitions and cross-references without waiting for
     language server elaboration.
   - **Emitted C99** (`.lake/build/ir/*.c`): inspect generated C code to evaluate memory boxing, reference-counting overhead (`lean_inc`/`lean_dec`), or
     FFI linkage.
   - **Binary `.olean` inspection**: run `Lean.readModuleData` scripts to audit kernel-level theorems and verify zero axioms without brittle text grepping.
5. **Hand off the diagnostic** -- proof failures -> `@lean-proof`; toolchain version mismatch -> `@lean-setup`; minimisation needed -> `@lean-mwe`; suspect
   upstream regression -> `@lean-bisect`; ready-to-file -> `@lean-pr`.

## Recovery & STOP

- Build result looks impossible (ghost errors, missing oleans for a built module) -> `lake clean`; for Mathlib, also `lake exe cache get`; re-run targeted
  build once. If still impossible, STOP and re-anchor.
- Build hangs > 10 min on a small target -> STOP, suspect dependency cycle or runaway elaboration; hand to `@lean-mwe` to isolate.
- `lake update` accidentally invoked mid-iteration -> STOP, `git diff lake-manifest.json`; revert unless the task is explicitly a dependency update.
- Bare `lean MyFile.lean` invoked instead of `lake env lean` -> STOP, results are unreliable; re-run inside the Lake env.

## Handoffs

- **Predecessors / successors**: see FM `handoffs`. Typical inbound: `@lean-setup` (after a clean install) or `@lean-proof` (after a tactic write). Typical
  outbound: `@lean-proof` (for active proof repair), `@lean-mwe` / `@lean-bisect` / `@lean-pr` for build failures surviving clean rebuilds.
- **Sister skill:** `@lean-setup` for toolchain repair; `@lean-proof` for interactive proving.
- **REDIRECT pointer:** `lean-build` slug routes here (preserved per Chesterton-protocol).

---

# Building Lean Projects with Lake

## Build rule of thumb

Use the repository's Lake environment for every command. Prefer
targeted builds while iterating, and only run the full suite when the
change is broad or ready for CI.

**Mathlib-specific:** fetch the Mathlib olean cache before build:

```bash
lake exe cache get
```

Use `lake exe cache get!` (with `!`) to force re-download if the cache
appears corrupt.

When building a large Lake project reduce verbosity to save on tokens:

```bash
lake build -q --log-level=info
```

For merge-conflict resolution or small fixes build only the affected
files: `lake build <Module>.Foo.Bar -q --log-level=info`. Often it is
fine to leave a complete build to CI.

## Lake command reference

```bash
lake env lean MyFile.lean              # check one file in the project env
lake env lean --version                # verify the active Lean toolchain
lake build <Module>.Foo.Bar -q --log-level=info
lake exe runLinter                     # linter pass
lake clean                             # remove build artifacts (current package only)
lake update <dep>                      # update one dependency intentionally
```

Do not use bare `lean MyFile.lean` inside a Lake project; it can bypass
the project toolchain, package path, and Lake environment.

## Stale artifact recovery

If a build result looks impossible, reset only generated artifacts:

```bash
lake clean
lake exe cache get        # if the project is Mathlib (otherwise omit)
lake build <Module>.Foo.Bar -q --log-level=info
```

Avoid `lake update` during routine validation unless the task is
explicitly a dependency update.

## Hex Build & Downstream Consumer-Link Patterns

### `precompileModules` for tactic-time search
When a tactic calls heavy Lean verification or search code during elaboration
(for example, `perm_group` calling `Kernel.certify` and `Group.ofGenerators`),
Lean executes it natively only when the owning library sets
`precompileModules` and the build loads its shared libraries (`lake build` and
`lake lean` do). Otherwise it runs in the interpreter.

Measured on 2026-10-05 (`hex-dev-full/reports/20261005-perm-group-precompile.md`),
one process at a time, single `perm_group` goal `Nat.card (closure S) = N`:

| Goal | Interpreted | Precompiled |
| :--- | :--- | :--- |
| Rubik's cube (U, R, F) as a subgroup of `S₅₄` | `65 s` | `1.4 s` (`46×` speedup) |
| Janko group `J₁` on 266 points | exceeds default `maxHeartbeats` | `28 s` |

Trade-off: each downstream user compiles and links the native shared library
once on their first build, in exchange for making multi-second tactic-time
search feasible under default heartbeats.

### Staged downstream consumer link check
Workspace builds can mask missing exports, broken `precompileModules` loading,
or FFI link-argument defects. Validate releases with a fresh downstream Lake
project (`hex-dev-full/scripts/release/consumer_check.py`):

1. Stage mirrors into `STAGE/<name>`, rewrite unpublished Hex dependencies to
   relative local paths (`path = "../<name>"`), and drop those entries from
   `lake-manifest.json` while keeping external pins (e.g., Mathlib, batteries).
2. Create `STAGE/consumer` requiring the aggregate package and build:
   - a module importing every published library umbrella,
   - aggregate entries' `test_modules` from the staged repositories in place,
   - every `Examples/*.lean` user story whose imports are all published, and
   - an executable (`consumer_link`) linking the full closure and calling
     native FFI code (e.g., `HexArith.Int.extGcd 240 46`).
3. Check non-aggregate libraries separately in `STAGE/helper-consumer` so an
   aggregate's default root cannot capture test-kit modules.

### Mathlib `.olean` cache-floor gate (`< 4000` hard fail)
If `lake exe cache get` silently fetches nothing or leaves a partial cache,
subsequent `lake build` calls rebuild Mathlib from source (causing a 24-hour
CI queue regression). Run `hex-dev-full/scripts/ci/check_no_mathlib_rebuild.sh`
from the repository root immediately after `lake exe cache get`:

```bash
mathlib_oleans=$(
  find .lake -type f -name '*.olean' -path '*/Mathlib/*' 2>/dev/null \
    | head -10000 \
    | wc -l \
    | tr -d '[:space:]'
) || mathlib_oleans=0
floor=4000
[ "$mathlib_oleans" -ge "$floor" ] || exit 1
```

Key design choices:
- Search anywhere under `.lake/` with `-path '*/Mathlib/*'` rather than a
  hardcoded build directory, since Lake's layout has shifted across versions.
- Cap traversal with `head -10000` and set `floor=4000` (well below Mathlib
  v4.30's ~6000 `.olean` files, high enough to catch empty or partial fetches).
- On failure (exit `1`), emit diagnostic dumps of the first 30 `.olean` paths
  under `.lake/` and `.lake` `build` directories (up to `maxdepth 6`).

### Publish-out mirror manifest integrity & `precompileModules` justification gate
Release manifests can silently drift from `lakefile.lean` or leak internal
tooling when edited by hand. Validate publish-out mirrors with
`hex-dev-full/scripts/release/check_released_manifest.py`:

- **Schema & tree hygiene**: reject retired dev-instrument keys and any
  `keep_paths` entry that widens into `UNPUBLISHED_TREES`.
- **Single source of truth**: derive `precompile_modules` directly from
  `lakefile.lean` rather than duplicating the list in YAML release manifests.
- **Justification requirement**: require every published `precompileModules`
  library either to carry `@[extern]` or to cite both a `reports/` measurement
  and a `SPEC` justification explaining why native shared-library loading is
  warranted for downstream consumers.

---

## See also

- [`../../templates/Template_Lakefile.md`](../../templates/core/Template_Lakefile.md) -- Template: Annotated lakefile and CI patterns
- [`../../references/lean4-module-dependency-guide.md`](../protocols/lean4-module-dependency-guide.md) -- DAG enforcement and splitting workflow
- [`../../references/lean4-lsp-guide.md`](../protocols/lean4-lsp-guide.md) -- Lean 4 Language Server Protocol comprehensive guide
- [`../lean-proof/SKILL.md`](../../skills/lean-proof/SKILL.md) -- Interactive LSP proving contract
