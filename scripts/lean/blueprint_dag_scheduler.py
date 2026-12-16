#!/usr/bin/env python3
"""Goedel-Architect DAG scheduler, Kimina header-batch grouper, and LeanHammer cascade.

Pure Python standard library (zero third-party dependencies).
Implements Wave F.3 proving pipeline primitives:
  - Goedel-Architect (arXiv:2606.06468): sorry_using DAG waves + isolated slicing
  - Kimina Lean Server (arXiv:2504.21230): header/body split + headerHash batch grouping
  - LeanHammer (arXiv:2506.07477): local hypothesis premise ranking + fail-closed cascade
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

_DECL_RE = re.compile(
    r"(?:^|\n)[ \t]*(?:@\[[^\n]*\][ \t]*\n?[ \t]*)*"
    r"(?:(?:private|protected|public|noncomputable|scoped)[ \t]+)*"
    r"(theorem|lemma|def)[ \t]+([A-Za-z_][A-Za-z0-9_.']*)"
)
_SORRY_USING_RE = re.compile(r"\bsorry_using\s*\[([^\]]*)\]")
_IDENT_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_.']*)\b")
_STOP_TOKENS = frozenset(
    {"forall", "exists", "Prop", "Type", "Sort", "fun", "let", "in", "by", "true", "false"}
)


def strip_lean_comments(src: str) -> str:
    """Mask Lean line/block comments and string literals while preserving offsets."""
    out: list[str] = []
    i = 0
    n = len(src)
    depth = 0
    while i < n:
        pair = src[i : i + 2]
        if depth > 0:
            if pair == "/-":
                depth += 1
                out.append("  ")
                i += 2
            elif pair == "-/":
                depth -= 1
                out.append("  ")
                i += 2
            else:
                out.append("\n" if src[i] == "\n" else " ")
                i += 1
        elif pair == "/-":
            depth = 1
            out.append("  ")
            i += 2
        elif pair == "--":
            while i < n and src[i] != "\n":
                out.append(" ")
                i += 1
        elif src[i] == '"':
            out.append(" ")
            i += 1
            while i < n and src[i] != '"':
                if src[i] == "\\" and i + 1 < n:
                    out.append("  ")
                    i += 2
                else:
                    out.append("\n" if src[i] == "\n" else " ")
                    i += 1
            if i < n:
                out.append(" ")
                i += 1
        else:
            out.append(src[i])
            i += 1
    return "".join(out)


def parse_blueprint_dag(source: str) -> dict[str, Any]:
    """Parse a Lean 4 blueprint file into parallel proving waves."""
    clean = strip_lean_comments(source)
    matches = list(_DECL_RE.finditer(clean))
    raw_nodes: list[dict[str, Any]] = []
    for idx, m in enumerate(matches):
        start = m.start() + (1 if m.group(0).startswith("\n") else 0)
        if idx + 1 < len(matches):
            nxt = matches[idx + 1]
            end = nxt.start() + (1 if nxt.group(0).startswith("\n") else 0)
        else:
            end = len(clean)
        line = clean[:start].count("\n") + 1
        raw_nodes.append(
            {
                "name": m.group(2),
                "kind": m.group(1),
                "line": line,
                "start": start,
                "end": end,
                "body": clean[start:end],
            }
        )

    known = {n["name"] for n in raw_nodes}
    nodes: list[dict[str, Any]] = []
    for raw in raw_nodes:
        explicit: set[str] = set()
        for sm in _SORRY_USING_RE.finditer(raw["body"]):
            for tok in sm.group(1).split(","):
                dep = tok.strip()
                if dep and dep != raw["name"] and dep in known:
                    explicit.add(dep)
        has_sorry = bool(re.search(r"\bsorry_using\b|\bsorry\b|\badmit\b", raw["body"]))
        after_name = raw["body"].find(raw["name"]) + len(raw["name"])
        inferred = {
            im.group(1)
            for im in _IDENT_RE.finditer(raw["body"][max(0, after_name) :])
            if im.group(1) != raw["name"] and im.group(1) in known and im.group(1) not in explicit
        }
        all_deps = sorted(explicit | inferred)
        nodes.append(
            {
                "name": raw["name"],
                "kind": raw["kind"],
                "line": raw["line"],
                "start": raw["start"],
                "end": raw["end"],
                "has_sorry": has_sorry,
                "explicit_deps": sorted(explicit),
                "inferred_deps": sorted(inferred),
                "all_deps": all_deps,
            }
        )

    in_deg: dict[str, int] = {n["name"]: len(n["all_deps"]) for n in nodes}
    dependents: dict[str, list[str]] = defaultdict(list)
    for n in nodes:
        for dep in n["all_deps"]:
            dependents[dep].append(n["name"])

    waves: list[list[str]] = []
    visited: set[str] = set()
    frontier = sorted(name for name, deg in in_deg.items() if deg == 0)
    while frontier:
        waves.append(frontier)
        nxt_frontier: list[str] = []
        for cur in frontier:
            visited.add(cur)
            for child in dependents.get(cur, []):
                in_deg[child] -= 1
                if in_deg[child] == 0:
                    nxt_frontier.append(child)
        frontier = sorted(nxt_frontier)

    remaining = [n["name"] for n in nodes if n["name"] not in visited]
    cycles = [remaining] if remaining else []
    sinks = sorted(n["name"] for n in nodes if not dependents.get(n["name"]))
    unproved = [n["name"] for n in nodes if n["has_sorry"]]

    return {
        "schema_version": 1,
        "nodes": nodes,
        "waves": waves,
        "sinks": sinks,
        "unproved_nodes": unproved,
        "cycles": cycles,
        "is_acyclic": len(cycles) == 0,
    }


def slice_isolated_context(source: str, dag: dict[str, Any], target_node: str) -> str:
    """Slice a blueprint file to header + transitive upstream dependencies of target_node."""
    by_name = {n["name"]: n for n in dag["nodes"]}
    if target_node not in by_name:
        raise KeyError(f"Unknown blueprint DAG node: {target_node}")
    needed: set[str] = set()
    stack = deque([target_node])
    while stack:
        cur = stack.pop()
        if cur in needed:
            continue
        needed.add(cur)
        for dep in by_name[cur]["all_deps"]:
            stack.append(dep)

    first_start = dag["nodes"][0]["start"] if dag["nodes"] else len(source)
    header = source[:first_start].rstrip()
    chunks = [
        source[n["start"] : n["end"]].strip()
        for n in dag["nodes"]
        if n["name"] in needed
    ]
    parts = [p for p in [header, *chunks] if p]
    return "\n\n".join(parts) + "\n"


def split_lean_header_and_body(snippet: str) -> dict[str, str]:
    """Split Lean snippet into canonical import/option header + body + SHA-256 header_hash."""
    lines = snippet.replace("\r\n", "\n").split("\n")
    header_lines: list[str] = []
    body_start = 0
    for idx, line in enumerate(lines):
        trimmed = line.strip()
        if (
            trimmed == ""
            or trimmed.startswith("--")
            or re.match(r"^(?:import|set_option|open|universe)\s+", trimmed)
        ):
            header_lines.append(line)
            body_start = idx + 1
        else:
            break
    header = "\n".join(header_lines).strip()
    body = "\n".join(lines[body_start:]).strip()
    norm = "\n".join(
        l.strip() for l in header.split("\n") if l.strip() and not l.strip().startswith("--")
    )
    header_hash = hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]
    return {"header": header, "body": body, "header_hash": header_hash}


def group_batch_by_header(items: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    """Group Kimina batch verification items by canonical header_hash for warm LRU reuse."""
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for item in items:
        split = split_lean_header_and_body(item["code"])
        groups[split["header_hash"]].append(
            {
                "custom_id": item["custom_id"],
                "header_hash": split["header_hash"],
                "header": split["header"],
                "body": split["body"],
            }
        )
    return dict(groups)


def build_hammer_cascade(
    goal_type: str,
    local_hyps: list[str],
    imports: list[str] | None = None,
    max_premises: int = 6,
) -> dict[str, Any]:
    """Rank local premises and emit a fail-closed LeanHammer / core tactic cascade."""
    imports = imports or []
    has_hammer = any(re.search(r"\bHammer\b", imp) for imp in imports)
    has_aesop = has_hammer or any(re.search(r"\b(?:Aesop|Mathlib)\b", imp) for imp in imports)
    has_duper = has_hammer or any(re.search(r"\bDuper\b", imp) for imp in imports)

    goal_tokens = {m.group(1) for m in _IDENT_RE.finditer(goal_type)} - _STOP_TOKENS
    scored: list[tuple[int, str]] = []
    for hyp in local_hyps:
        if ":" in hyp:
            name, typ = hyp.split(":", 1)
            name = name.strip()
        else:
            name, typ = hyp.strip(), hyp
        if not name:
            continue
        hyp_tokens = {m.group(1) for m in _IDENT_RE.finditer(typ)} - _STOP_TOKENS
        overlap = len(goal_tokens & hyp_tokens)
        if overlap > 0:
            scored.append((-overlap, name))
    scored.sort()
    ranked = [name for _, name in scored[: max(1, max_premises)]]
    plist = ", ".join(ranked)

    steps: list[dict[str, str]] = []
    if re.search(r"[0-9]|Nat|Int|\+|\-|<=|>=|<|>", goal_type):
        steps.append({"engine": "LeanCore", "tactic": "omega"})
    steps.append({"engine": "LeanCore", "tactic": f"grind [{plist}]" if plist else "grind"})
    if has_hammer:
        steps.append({"engine": "LeanHammer", "tactic": f"hammer [{plist}]" if plist else "hammer"})
    if has_aesop:
        steps.append({"engine": "Aesop", "tactic": "aesop"})
    if has_duper:
        steps.append({"engine": "Duper", "tactic": f"duper [{plist}]" if plist else "duper"})
    steps.append({"engine": "LeanCore", "tactic": f"simp_all [{plist}]" if plist else "simp_all"})

    return {
        "schema_version": 1,
        "ranked_local_premises": ranked,
        "hammer_available": has_hammer,
        "steps": steps,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Goedel-Architect Blueprint DAG Scheduler")
    parser.add_argument("blueprint", type=Path, help="Path to Lean 4 blueprint file")
    parser.add_argument("--slice", dest="slice_node", default=None, help="Emit isolated slice for node")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    source = args.blueprint.read_text(encoding="utf-8")
    dag = parse_blueprint_dag(source)
    if args.slice_node:
        sys.stdout.write(slice_isolated_context(source, dag, args.slice_node))
        return 0
    if args.json:
        sys.stdout.write(json.dumps(dag, indent=2) + "\n")
    else:
        print(f"Acyclic: {dag['is_acyclic']} | Nodes: {len(dag['nodes'])} | Sinks: {', '.join(dag['sinks'])}")
        for idx, wave in enumerate(dag["waves"]):
            print(f"  Wave {idx}: {', '.join(wave)}")
    return 0 if dag["is_acyclic"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
