"""Unit tests for corpus_report.py trace_symbols spans and two-axis report_renderer summaries (F3)."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

ALTPROOF_DIR = Path(__file__).resolve().parents[2] / "scripts" / "lean" / "altproof"
if str(ALTPROOF_DIR) not in sys.path:
    sys.path.insert(0, str(ALTPROOF_DIR))

import corpus_report  # noqa: E402
import report_renderer  # noqa: E402
import teaching_priority  # noqa: E402


@dataclass
class _DummyCandidate:
    route: str = "extraction-general"
    kind: str = "subexpr"
    evidence: str = "x * x"
    occurrences: int = 3
    estimated_lines_saved: int = 4


def _byte_span(source: str, substr: str) -> tuple[int, int]:
    idx = source.index(substr)
    start_b = len(source[:idx].encode("utf-8"))
    end_b = start_b + len(substr.encode("utf-8"))
    return start_b, end_b


def test_report_renderer_preserves_legacy_when_optional_fields_omitted() -> None:
    br = report_renderer.BlockReport(
        10,
        14,
        "rw [add_comm]\nrfl",
        [_DummyCandidate()],
    )
    blk_md = report_renderer.render_block(br)
    assert blk_md.startswith("#### proof at lines 10-14\n")
    assert "verbose score" not in blk_md
    assert "Two-axis summary:" not in blk_md

    file_md = report_renderer.render_file("Foo.lean", [br])
    assert file_md.startswith("## Foo.lean\n\n#### proof at lines 10-14\n")


def test_report_renderer_two_axis_summary_and_file_rollup() -> None:
    br1 = report_renderer.BlockReport(
        10,
        15,
        "rw [add_comm]\nrfl",
        [_DummyCandidate()],
        verbose_score=1.0,
        elegance_cost=0.7,
        kernel_cost=0.5,
        legibility_label="high",
    )
    br2 = report_renderer.BlockReport(
        20,
        24,
        "exact h",
        [_DummyCandidate()],
        verbose_score=0.5,
        elegance_cost=0.3,
        kernel_cost=0.2,
        legibility_label="standard",
    )
    summary = report_renderer.summarize_file_two_axis([br1, br2])
    assert summary["blocks"] == 2
    assert summary["candidates"] == 2
    assert summary["mean_verbose_score"] == 0.75
    assert summary["min_verbose_score"] == 0.5
    assert summary["mean_elegance_cost"] == 0.5
    assert summary["total_kernel_cost"] == 0.7
    assert summary["has_kernel_cost"] is True

    file_md = report_renderer.render_file("Foo.lean", [br1, br2])
    assert "Two-axis summary: {mean_verbose_score: 0.75, mean_elegance_cost: 0.50, total_kernel_cost: 0.70}." in file_md
    assert "#### proof at lines 10-15 - verbose score 1.00" in file_md
    assert "Two-axis summary: {elegance_cost: 0.70, kernel_cost: 0.50, legibility: 'high'}." in file_md


def test_corpus_report_uses_ilean_spans_and_teaching_priority_parses_verbose_score(
    tmp_path: Path, monkeypatch
) -> None:
    sandbox = tmp_path / "sandbox"
    lean_file = sandbox / "Pkg" / "Demo.lean"
    lean_file.parent.mkdir(parents=True)
    proof_body = (
        "  have a := (x * x + y) + (x * x + y)\n"
        "  have b := (x * x + y) + (x * x + y)\n"
        "  exact rfl"
    )
    source = (
        "private theorem helper_priv (x y : Nat) : True := by\n"
        + proof_body
        + "\n\n"
        + "example (x y : Nat) : True := by\n"
        + "  exact rfl\n"
    )
    lean_file.write_text(source, encoding="utf-8")

    # Provide authentic 0-based .ilean span naming `Pkg.Demo.helper_priv_ilean` on 1-based lines 1..4
    ilean_path = sandbox / ".lake" / "build" / "lib" / "Pkg" / "Demo.ilean"
    ilean_path.parent.mkdir(parents=True)
    ilean_path.write_text(
        json.dumps(
            {
                "module": "Pkg.Demo",
                "decls": {
                    "Pkg.Demo.helper_priv_ilean": [0, 0, 3, 11, 0, 16, 0, 27],
                },
                "references": {},
            }
        ),
        encoding="utf-8",
    )

    ast_path = sandbox / ".lake" / "build" / "ir" / "Pkg" / "Demo.ast.json"
    ast_path.parent.mkdir(parents=True)
    sb, eb = _byte_span(source, proof_body)
    ast_path.write_text(
        json.dumps(
            {
                "tactics": [
                    {"pos": {"byteIdx": sb}, "endPos": {"byteIdx": eb}, "heartbeats": 250}
                ]
            }
        ),
        encoding="utf-8",
    )

    out_dir = tmp_path / "out"
    monkeypatch.setattr(sys, "argv", ["corpus_report.py", str(sandbox), str(out_dir)])
    assert corpus_report.main() == 0

    md_path = out_dir / "Pkg" / "Demo.lean.md"
    assert md_path.exists()
    md = md_path.read_text(encoding="utf-8")
    assert "#### `helper_priv_ilean` (lines 2-4) - verbose score " in md
    assert "kernel_cost: 0.25" in md

    rows = teaching_priority.priority_list(out_dir)
    assert len(rows) == 1
    assert rows[0]["theorem"] == "helper_priv_ilean"
    assert rows[0]["verbose"] == 1.0


def test_corpus_report_modifier_and_example_fallback_without_ilean(tmp_path: Path) -> None:
    sandbox = tmp_path / "sandbox2"
    lean_file = sandbox / "Mod.lean"
    lean_file.parent.mkdir(parents=True)
    proof_body = (
        "  have a := (x * x + y) + (x * x + y)\n"
        "  have b := (x * x + y) + (x * x + y)\n"
        "  exact rfl"
    )
    source = (
        "noncomputable private lemma mod_lemma (x y : Nat) : True := by\n"
        "  exact rfl\n\n"
        "example (x y : Nat) : True := by\n"
        + proof_body
        + "\n"
    )
    lean_file.write_text(source, encoding="utf-8")

    ast_path = sandbox / ".lake" / "build" / "ir" / "Mod.ast.json"
    ast_path.parent.mkdir(parents=True)
    sb, eb = _byte_span(source, proof_body)
    ast_path.write_text(
        json.dumps({"tactics": [{"pos": sb, "endPos": eb}]}),
        encoding="utf-8",
    )

    res = corpus_report.report_one(ast_path, sandbox)
    assert res is not None
    _rel, _nb, _nc, md = res
    assert "#### `(example)` (lines 5-7) - verbose score " in md


def test_corpus_report_zero_based_ilean_two_line_theorem_last_line(tmp_path: Path) -> None:
    sandbox = tmp_path / "sandbox3"
    lean_file = sandbox / "TwoLine.lean"
    lean_file.parent.mkdir(parents=True)
    proof_body = "  have a := (x * x + y) + (x * x + y); have b := (x * x + y) + (x * x + y); exact rfl"
    source = "theorem t1 (x y : Nat) : True := by\n" + proof_body + "\n"
    lean_file.write_text(source, encoding="utf-8")

    # 0-based .ilean coords [0, 0, 1, ...] correspond to 1-based lines 1..2.
    ilean_path = sandbox / ".lake" / "build" / "lib" / "TwoLine.ilean"
    ilean_path.parent.mkdir(parents=True)
    ilean_path.write_text(
        json.dumps(
            {
                "module": "TwoLine",
                "decls": {"TwoLine.t1": [0, 0, 1, len(proof_body), 0, 8, 0, 10]},
                "references": {},
            }
        ),
        encoding="utf-8",
    )

    ast_path = sandbox / ".lake" / "build" / "ir" / "TwoLine.ast.json"
    ast_path.parent.mkdir(parents=True)
    sb, eb = _byte_span(source, proof_body)
    ast_path.write_text(
        json.dumps({"tactics": [{"pos": sb, "endPos": eb}]}),
        encoding="utf-8",
    )

    res = corpus_report.report_one(ast_path, sandbox)
    assert res is not None
    _rel, _nb, _nc, md = res
    assert "#### `t1` (lines 2-2) - verbose score " in md
    assert "(outside declarations)" not in md
