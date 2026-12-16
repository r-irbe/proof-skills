"""Corpus report driver - renders the whole-corpus elegance suite.

v3: candidates pass detect_v3 (v2 noise gate + named-term demotion)
with per-file module symbols - the suite carries the v3 candidate set.

Walks every traced ast.json under the LeanDojo sandbox build dir,
groups tactics into proof blocks (position-gap attribution, v1),
runs the extraction detector, and renders one Markdown report per
source file plus an INDEX.md sorted by candidate count.

Per-file reports are capped at MAX_BLOCKS_PER_FILE blocks (ranked
by total estimated saving) so the suite stays reviewable; the cap
and the omitted-block count are recorded in each report's header.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
if str(_Path(__file__).resolve().parent) not in _sys.path:
    _sys.path.insert(0, str(_Path(__file__).resolve().parent))

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

if __package__:
    from .cost_ranker import TwoAxisScore, cost
    from .extraction_detector import detect_v3, module_symbols
    from .legibility import score_block
    from .report_renderer import BlockReport, render_file
    from .trace_symbols import TraceIndex, attribute_theorem_spans, find_enclosing_theorem
else:
    from cost_ranker import TwoAxisScore, cost
    from extraction_detector import detect_v3, module_symbols
    from legibility import score_block
    from report_renderer import BlockReport, render_file
    from trace_symbols import TraceIndex, attribute_theorem_spans, find_enclosing_theorem

MAX_BLOCKS_PER_FILE = 50


def bytepos(p) -> int:
    """Read a nonnegative integral trace offset without coercing floats/bools."""
    value = p.get("byteIdx") if isinstance(p, dict) else p
    try:
        if isinstance(value, bool) or not isinstance(value, (int, str)):
            raise ValueError("expected integer")
        offset = int(value)
        if offset < 0:
            raise ValueError("negative offset")
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f"invalid trace byte offset: {value!r}") from exc
    return offset


def blocks_for_file(ast: dict, source: str) -> list[tuple[list, str]]:
    """Group tactic traces into (block, proof_text) pairs."""
    # Lean/LeanDojo offsets address UTF-8 bytes, not Python characters.
    byte_to_char = {0: 0}
    byte_offset = 0
    for index, character in enumerate(source, 1):
        byte_offset += len(character.encode("utf-8"))
        byte_to_char[byte_offset] = index
    blocks, cur = [], []
    for tc in ast.get("tactics", []):
        start_byte, end_byte = bytepos(tc["pos"]), bytepos(tc["endPos"])
        if start_byte > end_byte:
            raise ValueError("reversed trace byte range")
        if start_byte not in byte_to_char or end_byte not in byte_to_char:
            raise ValueError("trace byte range is out of bounds or splits a UTF-8 character")
        pos, end = byte_to_char[start_byte], byte_to_char[end_byte]
        if cur and pos != cur[-1][1]:
            blocks.append(cur)
            cur = []
        cur.append((pos, end))
    if cur:
        blocks.append(cur)
    out = []
    for b in blocks:
        out.append((b, "\n".join(source[p:e] for p, e in b)))
    return out


def decl_spans(source: str) -> list[tuple[str, int, int]]:
    """Declaration spans `(name, start_char, end_char)` derived from `trace_symbols`."""
    spans = attribute_theorem_spans(source)
    lines = source.splitlines(keepends=True)
    line_starts = [0]
    for ln in lines:
        line_starts.append(line_starts[-1] + len(ln))
    out: list[tuple[str, int, int]] = []
    for sp in spans:
        s0 = line_starts[min(max(0, sp.start_line - 1), len(line_starts) - 1)]
        s1 = line_starts[min(max(0, sp.end_line), len(line_starts) - 1)]
        out.append((sp.name, s0, max(s0, s1)))
    return out


def attribute_theorem(pos: int, spans: list) -> str:
    name = "(outside declarations)"
    for n, s0, s1 in spans:
        if s0 <= pos < s1:
            name = n
    return name


def _block_kernel_cost(ast: dict, byte_to_char: dict[int, int], c_start: int, c_end: int) -> float:
    total = 0.0
    for tc in ast.get("tactics", []):
        try:
            sb = bytepos(tc["pos"])
            eb = bytepos(tc["endPos"])
        except ValueError:
            continue
        p = byte_to_char.get(sb)
        e = byte_to_char.get(eb)
        if p is None or e is None or p < c_start or e > c_end:
            continue
        if "kernelCost" in tc and isinstance(tc["kernelCost"], (int, float)):
            total += float(tc["kernelCost"])
        elif "kernel_cost" in tc and isinstance(tc["kernel_cost"], (int, float)):
            total += float(tc["kernel_cost"])
        elif "heartbeats" in tc and isinstance(tc["heartbeats"], (int, float)):
            total += float(tc["heartbeats"]) / 1000.0
    return round(total, 4)


def report_one(
    ast_path: Path, sandbox: Path, index: TraceIndex | None = None
) -> tuple[str, int, int, str] | None:
    """Render one file's report. Returns (rel_source, n_blocks_with_cands,
    total_candidates, markdown) or None."""
    rel = ast_path.relative_to(sandbox / ".lake/build/ir")
    rel_source = str(rel)[: -len(".ast.json")] + ".lean"
    src = sandbox / rel_source
    if not src.exists():
        return None
    try:
        ast = json.loads(ast_path.read_text())
        source = src.read_bytes().decode("utf-8")
    except Exception:
        return None
    if index is None:
        index = TraceIndex(sandbox)
    file_syms = module_symbols(source)
    spans = attribute_theorem_spans(source, index=index, source_rel=rel_source)
    byte_to_char = {0: 0}
    byte_offset = 0
    for ch_idx, ch in enumerate(source, 1):
        byte_offset += len(ch.encode("utf-8"))
        byte_to_char[byte_offset] = ch_idx
    entries = []
    total = 0
    for b, proof_text in blocks_for_file(ast, source):
        cands = detect_v3(proof_text, file_symbols=file_syms)
        if not cands:
            continue
        total += len(cands)
        ls = source[: b[0][0]].count("\n") + 1
        le = source[: b[-1][1]].count("\n") + 1
        thm = find_enclosing_theorem(ls, spans) or "(outside declarations)"
        trimmed = proof_text.strip()
        leg = score_block(trimmed)
        vs = round(float(leg["verbose_score"]), 2)
        kc = _block_kernel_cost(ast, byte_to_char, b[0][0], b[-1][1])
        n_lines = trimmed.count("\n") + 1
        ec = round(cost(n_lines, kernel_cost=kc), 2)
        lbl = (
            "high"
            if vs >= 0.8 and not leg["has_semicolons"]
            else ("standard" if vs >= 0.5 else "heavy")
        )
        saving = sum(c.estimated_lines_saved for c in cands)
        br = BlockReport(
            ls,
            le,
            trimmed,
            cands[:3],
            theorem=thm,
            two_axis_scores=[
                TwoAxisScore(elegance_cost=ec, kernel_cost=kc, legibility=lbl)
            ],
            verbose_score=vs,
            elegance_cost=ec,
            kernel_cost=kc,
            legibility_label=lbl,
        )
        entries.append((saving, br))
    if not entries:
        return None
    entries.sort(key=lambda e: -e[0])
    omitted = max(0, len(entries) - MAX_BLOCKS_PER_FILE)
    kept = [e[1] for e in entries[:MAX_BLOCKS_PER_FILE]]
    md = render_file(rel_source, kept)
    # theorem-attributed section titles (S2): rewrite the per-block
    # "#### proof at lines A-B" headers to name the enclosing theorem.
    by_span: dict[tuple[str, str], str] = {}
    by_line: dict[str, str] = {}
    for _saving, br in entries:
        thm_name = getattr(br, "theorem", "?")
        by_span[(str(br.line_start), str(br.line_end))] = thm_name
        by_line[str(br.line_start)] = thm_name

    def _sub(m):
        thm_name = by_span.get((m.group(1), m.group(2)), by_line.get(m.group(1), "?"))
        suffix = m.group(3) or ""
        return f"#### `{thm_name}` (lines {m.group(1)}-{m.group(2)}){suffix}"

    md = re.sub(
        r"#### proof at lines (\d+)-(\d+)( - verbose score [\d.]+)?",
        _sub,
        md,
    )
    if omitted:
        md += (
            f"\n> {omitted} further block(s) with candidates omitted "
            f"(cap {MAX_BLOCKS_PER_FILE}/file, ranked by estimated saving).\n"
        )
    return rel_source, len(entries), total, md


def main() -> int:
    sandbox = Path(sys.argv[1])
    out_dir = Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    trace_index = TraceIndex(sandbox)
    index = []
    n_files = n_blocks = n_cands = 0
    for ast_path in sorted((sandbox / ".lake/build/ir").rglob("*.ast.json")):
        r = report_one(ast_path, sandbox, index=trace_index)
        if r is None:
            continue
        rel, nb, nc, md = r
        n_files += 1
        n_blocks += nb
        n_cands += nc
        target = out_dir / (rel + ".md")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(md)
        index.append((nc, nb, rel))
    index.sort(reverse=True)
    lines = [
        "# Elegance report suite - index",
        "",
        (f"{n_files} files with candidates; {n_blocks} proof blocks; {n_cands} candidates."),
        "",
        "| candidates | blocks | file |",
        "|---|---|---|",
    ]
    for nc, nb, rel in index:
        lines.append(f"| {nc} | {nb} | [{rel}]({rel}.md) |")
    (out_dir / "INDEX.md").write_text("\n".join(lines) + "\n")
    print(f"SUITE: {n_files} files, {n_blocks} blocks, {n_cands} candidates -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
