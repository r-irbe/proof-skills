#!/usr/bin/env python3
"""Verify that every cited `rule-lean-*` id resolves in the pinned engine's rule catalog.

Docs, guardrails and handbooks name `lean-rules` ids (for example
`rule-lean-no-native-decide`). This gate reads the embedded engine's
`tools/lean-lsp-mcp/rules/rule-catalog.v1.json` (stdlib JSON, no YAML) and fails
when a cited id is absent from it, so a renamed or removed rule cannot leave a
dangling citation behind. Citing a `deprecated` rule is reported as a warning.

Exit codes:
  0  Every cited id resolves.
  1  A dangling citation, or the catalog is missing or invalid.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENGINE_DIR = "tools/lean-lsp-mcp"
DEFAULT_CATALOG = ROOT / ENGINE_DIR / "rules" / "rule-catalog.v1.json"
CATALOG_SCHEMA = "lean-rules-catalog.v1"
TEXT_SUFFIXES = {".md", ".py", ".json", ".yml", ".yaml", ".toml", ".sh", ".lean", ".mjs", ".js", ".txt"}
# A trailing `{`/`*` marks a family pattern such as `rule-lean-no-unbounded-{a,b}`, not an id.
RULE_ID_RE = re.compile(r"(?<![A-Za-z0-9_-])(rule-lean-[a-z0-9]+(?:-[a-z0-9]+)*)(?![A-Za-z0-9_{*-])")


def load_catalog(path: Path) -> tuple[dict[str, str], list[str]]:
    """Return ({rule_id: status}, errors)."""
    if not path.is_file():
        return {}, [
            f"rule catalog not found: {path} (the pinned engine predates rule-catalog.v1.json; "
            f"bump {ENGINE_DIR} and tools/lean-lsp-mcp.pin, then run scripts/check-engine-pin)"
        ]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {}, [f"invalid rule catalog {path}: {exc}"]
    if not isinstance(data, dict) or data.get("schema") != CATALOG_SCHEMA:
        return {}, [f"rule catalog {path} must declare schema {CATALOG_SCHEMA!r}"]
    entries = data.get("entries")
    if not isinstance(entries, list):
        return {}, [f"rule catalog {path} has no 'entries' list"]
    statuses: dict[str, str] = {}
    for entry in entries:
        if isinstance(entry, dict) and isinstance(entry.get("rule_id"), str):
            statuses[entry["rule_id"]] = str(entry.get("status", ""))
    return statuses, []


def tracked_files(root: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        capture_output=True,
        check=True,
    )
    names = [n for n in proc.stdout.decode("utf-8").split("\0") if n]
    return [n for n in names if n != ENGINE_DIR and not n.startswith(ENGINE_DIR + "/")]


def find_citations(root: Path, files: list[str]) -> dict[str, list[str]]:
    """Return {rule_id: ["path:line", ...]} for every cited id."""
    cites: dict[str, list[str]] = {}
    for rel in sorted(files):
        path = root / rel
        if path.suffix not in TEXT_SUFFIXES or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            for match in RULE_ID_RE.finditer(line):
                cites.setdefault(match.group(1), []).append(f"{rel}:{lineno}")
    return cites


def check(root: Path, files: list[str], catalog: Path) -> tuple[list[str], list[str], int]:
    statuses, errors = load_catalog(catalog)
    if errors:
        return errors, [], 0
    warnings: list[str] = []
    cites = find_citations(root, files)
    for rule_id, sites in sorted(cites.items()):
        status = statuses.get(rule_id)
        if status is None:
            errors.append(f"dangling rule id {rule_id!r} (not in {catalog.name}) cited at {', '.join(sites)}")
        elif status == "deprecated":
            warnings.append(f"deprecated rule id {rule_id!r} cited at {', '.join(sites)}")
    return errors, warnings, len(cites)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify cited rule-lean-* ids against the engine rule catalog.")
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG, help="rule-catalog.v1.json to resolve against")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    args = parser.parse_args(argv)

    errors, warnings, n_ids = check(ROOT, tracked_files(ROOT), args.catalog)
    for message in warnings:
        print(f"WARN: {message}")
    for message in errors:
        print(f"ERROR: {message}")
    if errors or (args.strict and warnings):
        print(f"FAILED: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    print(f"PASS: {n_ids} cited rule id(s) resolve, {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
