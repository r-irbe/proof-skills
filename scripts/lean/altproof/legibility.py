"""Legibility-cost v1 (S7) + Structural Logic Golfer & Semicolon Detector (Proposal 9A).

Scores a tactic proof block on:
  1. Verbose-lean4 discourse-move renderability (`steps`, `renderable`, `verbose_score`, `heavy_steps`).
  2. `numina-lean-agent` semicolon line-compression detector (`has_semicolons`, `semicolon_lines`)
     and 6-pattern structural golf opportunities (`golf_opportunities`).

Scoped Unicode policy (INV-001; typographic-free by default).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

if __package__:
    from .have_cluster import detect_structural_golf_opportunities
    from .trace_symbols import TheoremSpan, TraceIndex, attribute_theorem_spans
else:
    from have_cluster import detect_structural_golf_opportunities
    from trace_symbols import TheoremSpan, TraceIndex, attribute_theorem_spans


@dataclass
class StepScore:
    step: str
    renderable: bool


RENDERABLE_PATTERNS = [
    re.compile(r"^exact\s+\S"),
    re.compile(r"^apply\s+\S"),
    re.compile(r"^have\b(?:\s+\w+\s*:?=?\s*\S+|\s*:\s*\S+|\s*:=\s*\S+)"),
    re.compile(r"^(unfold|simp|simp_rw|rw|erw)\b"),
    re.compile(
        r"^(linarith|nlinarith|omega|ring|ring_nf|field_simp"
        r"|positivity|norm_num|rfl|exact\?|aesop|grind|decide|bv_decide|kernel_decide"
        r"|sum_congr_ring|calc_ring_sum|gcongr_pos|finset_nonneg|finset_mono"
        r"|convex_comb|markov_row_sum|matrix_pos|sup_norm_scale|deriv_quot_ring"
        r"|fin_border_simp|wellformed_tac|channel_fields|eqsat_rw|eqsat_rw_sair|egg_rw"
        r"|backchain|contra_direct|grind_close|push|alt_proof|kernel_alt_proof|sair_alt_proof"
        r"|elegance\?|bfs_elegance\?|sair_elegance\?|kernel_elegance\?)\b"
    ),
    re.compile(
        r"^(constructor|refine|use|exists|intro|intros|induction"
        r"|cases|rcases|obtain|fin_cases)\b"
    ),
]


def load_shapes(_route_table_path: Path) -> list[re.Pattern]:
    """Kept for CLI compatibility; v1 uses RENDERABLE_PATTERNS."""
    return RENDERABLE_PATTERNS


def detect_semicolon_lines(proof_text: str) -> list[dict]:
    """Detect lines chaining multiple tactics with `;` (excluding `<;>` combinators and strings)."""
    hits: list[dict] = []
    for idx, raw_ln in enumerate((proof_text or "").splitlines(), start=1):
        stripped = raw_ln.strip()
        if not stripped or stripped.startswith("--"):
            continue
        # Mask `<;>` so only sequential `;` chains are flagged
        masked = stripped.replace("<;>", "   ")
        if ";" in masked:
            hits.append(
                {
                    "line": idx,
                    "text": stripped[:100],
                    "pattern": "SEMICOLON_LINE_COMPRESSION",
                }
            )
    return hits


def score_block(
    proof_text: str, patterns: list[re.Pattern] | None = None
) -> dict:
    patterns = patterns if patterns is not None else RENDERABLE_PATTERNS
    steps = [
        ln.strip()
        for ln in (proof_text or "").splitlines()
        if ln.strip() and not ln.strip().startswith("--")
    ]
    scored = [
        StepScore(
            step=st[:80],
            renderable=any(p.search(st) for p in patterns) and ";" not in st.replace("<;>", ""),
        )
        for st in steps
    ]
    total = len(scored)
    renderable = sum(1 for s in scored if s.renderable)
    semicolons = detect_semicolon_lines(proof_text or "")
    golf_opps = detect_structural_golf_opportunities(proof_text or "")
    return {
        "steps": total,
        "renderable": renderable,
        "verbose_score": (renderable / total) if total else 1.0,
        "heavy_steps": [s.step for s in scored if not s.renderable][:5],
        "has_semicolons": len(semicolons) > 0,
        "semicolon_lines": semicolons,
        "golf_opportunities": golf_opps,
    }


def _extract_proof_body(span_text: str, start_line: int) -> tuple[str, int]:
    """Extract the proof body after the declaration's top-level `:=` (and optional `by`).

    Returns `(body_text, body_start_line_1based)` preserving line alignment.
    """
    n = len(span_text)
    i = 0
    depth = 0
    block_depth = 0
    in_line_comment = False
    in_string = False

    while i < n:
        ch = span_text[i]
        nxt = span_text[i + 1] if i + 1 < n else ""

        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
            i += 1
            continue

        if block_depth > 0:
            if ch == "/" and nxt == "-":
                block_depth += 1
                i += 2
            elif ch == "-" and nxt == "/":
                block_depth -= 1
                i += 2
            else:
                i += 1
            continue

        if in_string:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue

        if ch == '"':
            in_string = True
            i += 1
            continue
        if ch == "/" and nxt == "-":
            block_depth = 1
            i += 2
            continue
        if ch == "-" and nxt == "-":
            in_line_comment = True
            i += 2
            continue

        if ch in "({[":
            depth += 1
            i += 1
            continue
        if ch in ")}]" and depth > 0:
            depth -= 1
            i += 1
            continue

        if depth == 0 and ch == ":" and nxt == "=":
            line_offset = span_text[:i].count("\n")
            pos = i + 2
            while pos < n and span_text[pos] in (" ", "\t"):
                pos += 1
            if span_text[pos : pos + 2] == "by" and (
                pos + 2 == n or span_text[pos + 2] in (" ", "\t", "\n", "\r")
            ):
                pos += 2
                while pos < n and span_text[pos] in (" ", "\t"):
                    pos += 1
            if pos < n and span_text[pos] == "\n":
                return span_text[pos + 1 :], start_line + line_offset + 1
            return span_text[pos:], start_line + line_offset

        i += 1

    return span_text, start_line


def score_file(
    lean_path: Path,
    patterns: list[re.Pattern] | None = None,
    index: TraceIndex | None = None,
    source_rel: str = "",
) -> dict:
    """Score each theorem/declaration span in `lean_path` independently using `trace_symbols`."""
    patterns = patterns if patterns is not None else RENDERABLE_PATTERNS
    source_text = lean_path.read_text(encoding="utf-8")
    lines = source_text.splitlines()
    rel = source_rel or lean_path.name
    spans: list[TheoremSpan] = attribute_theorem_spans(
        source_text, index=index, source_rel=rel
    )

    theorems: list[dict] = []
    for sp in spans:
        lo = max(1, sp.start_line)
        hi = min(len(lines), max(lo, sp.end_line))
        span_text = "\n".join(lines[lo - 1 : hi])
        body_text, body_start_line = _extract_proof_body(span_text, lo)
        res = score_block(body_text, patterns)
        for item in res["semicolon_lines"]:
            item["line"] = body_start_line + int(item["line"]) - 1
        for item in res["golf_opportunities"]:
            item["line"] = body_start_line + int(item["line"]) - 1
        theorems.append(
            {
                "theorem": sp.name,
                "start_line": sp.start_line,
                "end_line": sp.end_line,
                "span_source": sp.source,
                **res,
            }
        )

    total_steps = sum(int(t["steps"]) for t in theorems)
    total_renderable = sum(int(t["renderable"]) for t in theorems)
    semicolon_count = sum(len(t["semicolon_lines"]) for t in theorems)
    golf_opportunity_count = sum(len(t["golf_opportunities"]) for t in theorems)
    return {
        "file": str(lean_path),
        "theorem_count": len(theorems),
        "theorems": theorems,
        "summary": {
            "total_steps": total_steps,
            "total_renderable": total_renderable,
            "verbose_score": (total_renderable / total_steps) if total_steps else 1.0,
            "has_semicolons": semicolon_count > 0,
            "semicolon_count": semicolon_count,
            "golf_opportunity_count": golf_opportunity_count,
        },
    }


def main(argv: list[str]) -> int:
    rest = argv[1:]
    if any(
        arg in ("--file", "--trace-root", "--source-rel", "--route-table", "-h", "--help")
        or arg.startswith("--file=")
        or arg.startswith("--trace-root=")
        or arg.startswith("--source-rel=")
        or arg.startswith("--route-table=")
        for arg in rest
    ):
        parser = argparse.ArgumentParser(
            prog="legibility.py",
            description="Score Lean proof block or per-theorem file legibility and structural golf opportunities.",
        )
        parser.add_argument("--file", type=Path, required=True, help="Path to .lean file")
        parser.add_argument("--trace-root", type=Path, default=None, help="Optional Lake project root for .ilean spans")
        parser.add_argument("--source-rel", default="", help="Optional relative path key inside TraceIndex")
        parser.add_argument("--route-table", default="-", help="Route table JSON path or '-'")
        args = parser.parse_args(rest)
        patterns = (
            RENDERABLE_PATTERNS
            if args.route_table == "-"
            else load_shapes(Path(args.route_table))
        )
        index = TraceIndex(args.trace_root) if args.trace_root is not None else None
        payload = score_file(
            args.file,
            patterns=patterns,
            index=index,
            source_rel=args.source_rel,
        )
        print(json.dumps(payload, indent=2))
        return 0

    if len(argv) < 3:
        print(
            "usage: legibility.py <route-table.json|-> <block-file> | --file <file.lean>",
            file=sys.stderr,
        )
        return 2
    patterns = (
        RENDERABLE_PATTERNS if argv[1] == "-" else load_shapes(Path(argv[1]))
    )
    block = Path(argv[2]).read_text(encoding="utf-8")
    print(json.dumps(score_block(block, patterns), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
