# bin Peanut

CLI entrypoint wrapper for the `proof-skills` Python CLI.

## Interface

- [lean-skills](./lean-skills): POSIX shell wrapper that resolves `SCRIPT_DIR` and `exec`s `python3 ../scripts/lean/lean_skills.py "$@"`.

## Invariants

- Runs with `set -euo pipefail` so path resolution failures abort before invoking Python.
- Forwards all CLI arguments verbatim (`"$@"`) to `scripts/lean/lean_skills.py`.

## Side Effects

- Replaces the shell process with `python3` via `exec`; any side effects depend on the forwarded `lean_skills.py` subcommand.

## Verification

- `bash -n bin/lean-skills && python3 scripts/lean/lean_skills.py --help`
