"""Unit tests for legibility.py anonymous have support and per-theorem --file mode (F2)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ALTPROOF_DIR = Path(__file__).resolve().parents[2] / "scripts" / "lean" / "altproof"
if str(ALTPROOF_DIR) not in sys.path:
    sys.path.insert(0, str(ALTPROOF_DIR))

import cli  # noqa: E402
import legibility  # noqa: E402
from trace_symbols import TraceIndex  # noqa: E402


def test_anonymous_have_is_renderable_in_score_block() -> None:
    block = """have : a = b := h
have := rfl
exact this
"""
    res = legibility.score_block(block)
    assert res["steps"] == 3
    assert res["renderable"] == 3
    assert res["verbose_score"] == 1.0
    assert res["heavy_steps"] == []


def test_score_file_isolates_per_theorem_spans_and_adjusts_lines(tmp_path: Path) -> None:
    lean_file = tmp_path / "Sample.lean"
    lean_file.write_text(
        """theorem first_thm (a b : Nat) (h : a = b) : b = a := by
  have h1 : a = b := h
  exact h1.symm

private lemma second_thm (x : Nat) (hx : x > 0) : x >= 1 := by
  have h_dup : x > 0 := hx
  have h_dup2 : x > 0 := hx
  omega

example (p : Nat \u00d7 Nat) : p.1 = p.1 := by
  have a := p.1
  have b := p.2
  rfl
""",
        encoding="utf-8",
    )

    res = legibility.score_file(lean_file)
    assert res["theorem_count"] == 3
    names = [t["theorem"] for t in res["theorems"]]
    assert names == ["first_thm", "second_thm", "(example)"]

    first = res["theorems"][0]
    assert first["golf_opportunities"] == []

    second = res["theorems"][1]
    circ = [g for g in second["golf_opportunities"] if g["pattern"] == "CIRCULAR_HAVE_DETOUR"]
    assert len(circ) == 1
    assert circ[0]["line"] == 7

    ex = res["theorems"][2]
    projs = [g for g in ex["golf_opportunities"] if g["pattern"] == "MULTILINE_PROJECTION_DESTRUCTURE"]
    assert len(projs) == 1
    assert projs[0]["line"] == 11

    assert res["summary"]["golf_opportunity_count"] >= 2


def test_score_file_uses_ilean_spans_when_trace_root_provided(tmp_path: Path) -> None:
    lean_file = tmp_path / "Mod.lean"
    lean_file.write_text(
        """theorem alpha : True := by
  exact True.intro

theorem beta (a b : Nat) (h : a + b <= 10) : a <= 10 := by
  have ha : a <= a + b := Nat.le_add_right a b
  omega
""",
        encoding="utf-8",
    )
    ilean_dir = tmp_path / ".lake" / "build" / "lib"
    ilean_dir.mkdir(parents=True)
    # Lean 4 .ilean coords are 0-based: alpha is 1-based lines 1..2 ([0..1]),
    # beta is 1-based lines 4..6 ([3..5]).
    (ilean_dir / "Mod.ilean").write_text(
        json.dumps(
            {
                "module": "Mod",
                "decls": {
                    "Mod.alpha": [0, 0, 1, 9, 0, 8, 0, 13],
                    "Mod.beta": [3, 0, 5, 7, 3, 8, 3, 12],
                },
                "references": {},
            }
        ),
        encoding="utf-8",
    )

    idx = TraceIndex(tmp_path)
    res = legibility.score_file(lean_file, index=idx, source_rel="Mod.lean")
    assert res["theorem_count"] == 2
    t_alpha, t_beta = res["theorems"]
    assert t_alpha["theorem"] == "alpha"
    assert t_alpha["span_source"] == "ilean"
    assert t_alpha["start_line"] == 1
    assert t_alpha["end_line"] == 2
    assert t_alpha["steps"] == 1
    assert t_alpha["verbose_score"] == 1.0

    # Final line (`omega`) must not be truncated; ha is implicitly consumed.
    assert t_beta["theorem"] == "beta"
    assert t_beta["span_source"] == "ilean"
    assert t_beta["start_line"] == 4
    assert t_beta["end_line"] == 6
    assert t_beta["steps"] == 2
    assert t_beta["golf_opportunities"] == []


def test_legibility_cli_preserves_legacy_and_supports_file_mode(
    tmp_path: Path, capsys
) -> None:
    block_file = tmp_path / "block.lean"
    block_file.write_text("have : 1 = 1 := rfl\nexact this\n", encoding="utf-8")

    rc_legacy = legibility.main(["legibility.py", "-", str(block_file)])
    assert rc_legacy == 0
    legacy_out = json.loads(capsys.readouterr().out)
    assert legacy_out["steps"] == 2
    assert legacy_out["verbose_score"] == 1.0

    lean_file = tmp_path / "File.lean"
    lean_file.write_text("theorem t : True := by\n  trivial\n", encoding="utf-8")
    rc_file = cli.main(["legibility", "--file", str(lean_file)])
    assert rc_file == 0
    file_out = json.loads(capsys.readouterr().out)
    assert file_out["theorem_count"] == 1
    assert file_out["theorems"][0]["theorem"] == "t"

    rc_err = legibility.main(["legibility.py"])
    assert rc_err == 2


def test_score_block_ignores_semicolons_in_comments_and_strings() -> None:
    clean_block = """  exact h -- note: step 1; step 2
  have s := "a;b"
  have t := "escaped \\" ; quote"
  /- nested /- comment ; -/ outer ; -/
  have c : Char := ';'
  induction n <;> simp
  exact s
"""
    res = legibility.score_block(clean_block)
    assert res["has_semicolons"] is False
    assert res["semicolon_lines"] == []
    assert res["steps"] == 6
    assert res["renderable"] == 6
    assert res["verbose_score"] == 1.0

    mixed_block = """  exact h -- comment; ignored
  have s := "a;b"
  intro x; exact x
"""
    res2 = legibility.score_block(mixed_block)
    assert res2["has_semicolons"] is True
    assert len(res2["semicolon_lines"]) == 1
    assert res2["semicolon_lines"][0]["line"] == 3


def test_score_file_skips_non_proof_decls_and_docstrings_with_and_without_trace(
    tmp_path: Path,
) -> None:
    lean_file = tmp_path / "Mixed.lean"
    lean_file.write_text(
        """/-- Docstring with ; semicolon and
    multiple lines for a structure. -/
structure Rec where
  x : Nat := 0
  y : Bool

/-- Inductive docstring. -/
inductive Mode
  | fast
  | slow

abbrev Pair := Nat × Nat

/-- Data def without tactic proof. -/
def compute (r : Rec) : Nat :=
  r.x + 1

/-- Term-mode theorem without `by`. -/
theorem term_id (n : Nat) : n = n := rfl

/-
theorem commented_out : True := by
  intro x; exact x
-/

/-- Theorem with `let` in its statement type and a real `:= by` body. -/
theorem stmt_with_let :
    let v : Nat := 1
    v = 1 := by
  decide

theorem real_heavy_and_semi (a b : Nat) : a + b = b + a := by
  intro h; exact h -- trailing; comment
  custom_tactic_step
""",
        encoding="utf-8",
    )

    ilean_dir = tmp_path / ".lake" / "build" / "lib"
    ilean_dir.mkdir(parents=True)
    # Include all non-proof decls whose .ilean spans start at their docstrings.
    (ilean_dir / "Mixed.ilean").write_text(
        json.dumps(
            {
                "module": "Mixed",
                "decls": {
                    "Mixed.Rec": [0, 0, 4, 10, 2, 10, 2, 13],
                    "Mixed.Mode": [6, 0, 9, 8, 7, 10, 7, 14],
                    "Mixed.Pair": [11, 0, 11, 24, 11, 7, 11, 11],
                    "Mixed.compute": [13, 0, 15, 9, 14, 4, 14, 11],
                    "Mixed.term_id": [17, 0, 18, 42, 18, 8, 18, 15],
                    "Mixed.stmt_with_let": [25, 0, 29, 8, 26, 8, 26, 21],
                    "Mixed.real_heavy_and_semi": [31, 0, 33, 20, 32, 8, 32, 27],
                },
                "references": {},
            }
        ),
        encoding="utf-8",
    )

    idx = TraceIndex(tmp_path)
    for res in (
        legibility.score_file(lean_file, index=idx, source_rel="Mixed.lean"),
        legibility.score_file(lean_file),
    ):
        assert [t["theorem"] for t in res["theorems"]] == [
            "stmt_with_let",
            "real_heavy_and_semi",
        ]
        stmt_thm, heavy_thm = res["theorems"]
        assert stmt_thm["steps"] == 1
        assert stmt_thm["verbose_score"] == 1.0
        assert heavy_thm["has_semicolons"] is True
        assert [s["line"] for s in heavy_thm["semicolon_lines"]] == [33]
        assert heavy_thm["heavy_steps"] == [
            "intro h; exact h",
            "custom_tactic_step",
        ]

