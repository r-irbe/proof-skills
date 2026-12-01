#!/usr/bin/env bash
set -euo pipefail

KIT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLCHAIN_FILE="$KIT_DIR/lean-toolchain"
ORIG_TOOLCHAIN="$(cat "$TOOLCHAIN_FILE")"

restore_toolchain() {
  printf '%s\n' "$ORIG_TOOLCHAIN" > "$TOOLCHAIN_FILE"
}
trap restore_toolchain EXIT

for tc in "leanprover/lean4:v4.33.1" "leanprover/lean4:v4.34.1"; do
  echo "=== Building LeanKernelKit with $tc ==="
  printf '%s\n' "$tc" > "$TOOLCHAIN_FILE"
  (cd "$KIT_DIR" && rm -rf .lake/build && lake build)
done

echo "[OK] LeanKernelKit passed dual-toolchain matrix (v4.33.1 & v4.34.1)"
