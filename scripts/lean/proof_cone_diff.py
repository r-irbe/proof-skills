#!/usr/bin/env python3
"""PROOF-LAW-4: lean4export NDJSON cone-diff profiler (sub.ndjson vs spec.ndjson).

Compares a submission's `lean4export` NDJSON against its `Spec` baseline NDJSON
to report:
  1. Expression (`ie`), name (`in`), and declaration-kind watermarks + deltas.
  2. Newly introduced declarations (`sub - spec`) grouped by namespace prefix.
  3. `PROOF-LAW` bloat indicators (`Lean.Omega`, `Int.Internal`, `Int.Linear`,
     `Lean.Grind`, heavy `Finset` combinators, and equation-compiler `_f`/`match_`
     auxiliary declarations).

Pure ASCII (INV-001).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


DECL_KINDS = ("thm", "def", "ax", "ind", "ctor", "rec", "opaque", "quot")
BLOAT_NAMESPACES = (
    "Lean.Omega",
    "Int.Internal",
    "Int.Linear",
    "Lean.Grind",
    "Finset",
    "Fintype",
)


@dataclass
class NdjsonStats:
    total_lines: int
    ie_count: int
    in_count: int
    decl_counts: dict[str, int]
    decls_by_name: dict[str, str]


def _resolve_name(names: dict[int, str], raw: Any) -> str:
    if isinstance(raw, str):
        return raw
    if isinstance(raw, int):
        return names.get(raw, f"#{raw}")
    if isinstance(raw, list) and len(raw) >= 2:
        parent = _resolve_name(names, raw[0])
        seg = str(raw[1])
        return seg if not parent else f"{parent}.{seg}"
    return str(raw)


def _register_name(names: dict[int, str], rec: Any) -> None:
    if isinstance(rec, dict):
        nid = rec.get("id")
        if isinstance(nid, int):
            if "str" in rec:
                parent = _resolve_name(names, rec.get("parent", 0)) if rec.get("parent") else ""
                seg = str(rec["str"])
                names[nid] = seg if not parent else f"{parent}.{seg}"
            elif "name" in rec:
                names[nid] = str(rec["name"])
    elif isinstance(rec, list) and len(rec) >= 3 and isinstance(rec[0], int):
        nid, parent_id, seg = rec[0], rec[1], str(rec[2])
        parent = names.get(parent_id, "") if isinstance(parent_id, int) and parent_id != 0 else ""
        names[nid] = seg if not parent else f"{parent}.{seg}"


def parse_ndjson(path: Path) -> NdjsonStats:
    names: dict[int, str] = {0: ""}
    ie_count = 0
    in_count = 0
    total_lines = 0
    decl_counts: Counter[str] = Counter()
    decls_by_name: dict[str, str] = {}

    with path.open("r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line:
                continue
            total_lines += 1
            obj = json.loads(line)
            if not isinstance(obj, dict):
                continue

            if "in" in obj:
                in_count += 1
                _register_name(names, obj["in"])
                continue

            if "ie" in obj:
                ie_count += 1
                continue

            for kind in DECL_KINDS:
                if kind in obj:
                    decl_counts[kind] += 1
                    payload = obj[kind]
                    if isinstance(payload, dict) and "name" in payload:
                        dname = _resolve_name(names, payload["name"])
                    elif isinstance(payload, list) and payload:
                        dname = _resolve_name(names, payload[0])
                    else:
                        dname = f"<{kind}:{decl_counts[kind]}>"
                    decls_by_name[dname] = kind
                    break

    return NdjsonStats(
        total_lines=total_lines,
        ie_count=ie_count,
        in_count=in_count,
        decl_counts=dict(decl_counts),
        decls_by_name=decls_by_name,
    )


def _namespace_bucket(decl_name: str) -> str:
    parts = decl_name.split(".")
    if len(parts) >= 2 and parts[0] in ("Lean", "Int", "Nat", "Finset", "List", "Submission", "Spec"):
        return f"{parts[0]}.{parts[1]}" if parts[0] in ("Lean", "Int") else parts[0]
    return parts[0]


def _is_eq_compiler_aux(decl_name: str) -> bool:
    return "._f" in decl_name or ".match_" in decl_name or "._sunfold" in decl_name


def compute_cone_diff(sub_path: Path, spec_path: Path, top_n: int = 15) -> dict[str, Any]:
    sub = parse_ndjson(sub_path)
    spec = parse_ndjson(spec_path)

    added_decls = {
        name: kind
        for name, kind in sub.decls_by_name.items()
        if name not in spec.decls_by_name
    }

    ns_hist: Counter[str] = Counter()
    bloat_counts: Counter[str] = Counter()
    eq_aux_decls: list[str] = []

    for name in sorted(added_decls):
        ns_hist[_namespace_bucket(name)] += 1
        for prefix in BLOAT_NAMESPACES:
            if name == prefix or name.startswith(prefix + "."):
                bloat_counts[prefix] += 1
        if _is_eq_compiler_aux(name):
            eq_aux_decls.append(name)

    ie_ratio = (sub.ie_count / spec.ie_count) if spec.ie_count > 0 else None

    return {
        "schema": "proof-skills.proof-cone-diff.v1",
        "sub_path": str(sub_path),
        "spec_path": str(spec_path),
        "sub": {
            "total_lines": sub.total_lines,
            "ie_count": sub.ie_count,
            "in_count": sub.in_count,
            "total_decls": len(sub.decls_by_name),
            "decl_counts": sub.decl_counts,
        },
        "spec": {
            "total_lines": spec.total_lines,
            "ie_count": spec.ie_count,
            "in_count": spec.in_count,
            "total_decls": len(spec.decls_by_name),
            "decl_counts": spec.decl_counts,
        },
        "delta": {
            "ie_delta": sub.ie_count - spec.ie_count,
            "ie_ratio": round(ie_ratio, 4) if ie_ratio is not None else None,
            "in_delta": sub.in_count - spec.in_count,
            "added_decls_count": len(added_decls),
        },
        "top_added_namespaces": ns_hist.most_common(top_n),
        "bloat_indicators": {
            "namespace_counts": dict(bloat_counts),
            "eq_compiler_aux_count": len(eq_aux_decls),
            "eq_compiler_aux_sample": eq_aux_decls[:top_n],
        },
    }


def format_report(diff: dict[str, Any]) -> str:
    sub = diff["sub"]
    spec = diff["spec"]
    d = diff["delta"]
    ratio_str = f"{d['ie_ratio']:.2f}x" if d["ie_ratio"] is not None else "n/a"
    lines = [
        "=== PROOF-LAW-4: lean4export Cone-Diff Report ===",
        f"Spec : {diff['spec_path']} (ie={spec['ie_count']}, in={spec['in_count']}, decls={spec['total_decls']})",
        f"Sub  : {diff['sub_path']} (ie={sub['ie_count']}, in={sub['in_count']}, decls={sub['total_decls']})",
        f"Delta: ie=+{d['ie_delta']} ({ratio_str} spec floor), in=+{d['in_delta']}, added_decls={d['added_decls_count']}",
        "",
        "Top added namespaces:",
    ]
    for ns, cnt in diff["top_added_namespaces"]:
        lines.append(f"  {ns:<24} {cnt}")
    bloat = diff["bloat_indicators"]
    lines.append("")
    lines.append("PROOF-LAW bloat indicators:")
    lines.append(f"  namespace_counts      : {bloat['namespace_counts']}")
    lines.append(f"  eq_compiler_aux_count : {bloat['eq_compiler_aux_count']}")
    if bloat["eq_compiler_aux_sample"]:
        lines.append(f"  eq_compiler_aux_sample: {bloat['eq_compiler_aux_sample']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="PROOF-LAW-4: Diff sub.ndjson vs spec.ndjson from lean4export."
    )
    parser.add_argument("sub_ndjson", type=Path, help="Submission lean4export NDJSON file")
    parser.add_argument("spec_ndjson", type=Path, help="Spec baseline lean4export NDJSON file")
    parser.add_argument("--top", type=int, default=15, help="Top N namespaces/samples to display")
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of text report")
    args = parser.parse_args(argv)

    diff = compute_cone_diff(args.sub_ndjson, args.spec_ndjson, top_n=args.top)
    if args.json:
        print(json.dumps(diff, indent=2))
    else:
        print(format_report(diff))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
