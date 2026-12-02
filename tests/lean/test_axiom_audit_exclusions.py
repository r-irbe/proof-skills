"""Unit tests for directory exclusions in scripts/lean/axiom_audit.py."""

from __future__ import annotations

import os
import sys
from pathlib import Path

SCRIPTS_LEAN = Path(__file__).resolve().parents[2] / "scripts" / "lean"
if str(SCRIPTS_LEAN) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_LEAN))

import axiom_audit  # noqa: E402


def _write_lean(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_extract_and_scan_exclude_build_and_dependency_dirs(tmp_path: Path) -> None:
    lean_dir = tmp_path / "MyProj"
    _write_lean(
        lean_dir / "Core.lean",
        "theorem real_thm : True := trivial\n",
    )
    for excluded in (".lake", ".git", "node_modules", "build"):
        _write_lean(
            lean_dir / excluded / "pkg" / "Ignored.lean",
            f"axiom bad_{excluded.strip('.')} : False\n"
            f"theorem ignored_{excluded.strip('.')} : True := trivial\n",
        )

    theorems = axiom_audit.extract_theorems(lean_dir)
    assert list(theorems.keys()) == ["Core"]
    assert axiom_audit.decl_names(theorems["Core"]) == ["real_thm"]

    raw_axioms = axiom_audit.scan_raw_axioms(lean_dir)
    assert raw_axioms == {}


def test_ancestor_directory_named_build_is_not_excluded(tmp_path: Path) -> None:
    lean_dir = tmp_path / "build" / "MyProj"
    _write_lean(
        lean_dir / "Alpha.lean",
        "axiom custom_ax : Prop\ntheorem alpha_thm : True := trivial\n",
    )
    _write_lean(
        lean_dir / "build" / "Generated.lean",
        "axiom generated_ax : Prop\ntheorem gen_thm : True := trivial\n",
    )

    theorems = axiom_audit.extract_theorems(lean_dir)
    assert list(theorems.keys()) == ["Alpha"]
    assert axiom_audit.decl_names(theorems["Alpha"]) == ["alpha_thm"]

    raw_axioms = axiom_audit.scan_raw_axioms(lean_dir)
    assert list(raw_axioms.keys()) == ["Alpha"]
    assert raw_axioms["Alpha"] == [(1, "custom_ax")]


def test_main_staleness_check_ignores_excluded_dirs(
    tmp_path: Path, monkeypatch
) -> None:
    lean_dir = tmp_path / "Proj"
    core_file = lean_dir / "Core.lean"
    _write_lean(core_file, "theorem core_ok : True := trivial\n")

    excluded_file = lean_dir / ".lake" / "packages" / "dep" / "Dep.lean"
    _write_lean(excluded_file, "theorem dep_thm : True := trivial\n")

    axiom_out = tmp_path / "axiom_output.txt"
    axiom_out.write_text("'core_ok' does not depend on any axioms\n", encoding="utf-8")

    # Make Core.lean older than axiom_out, but .lake/.../Dep.lean newer than axiom_out.
    base_ts = axiom_out.stat().st_mtime
    os.utime(core_file, (base_ts - 100.0, base_ts - 100.0))
    os.utime(excluded_file, (base_ts + 100.0, base_ts + 100.0))

    report_path = tmp_path / "axiom_audit.md"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "axiom_audit.py",
            "--lean-dir",
            str(lean_dir),
            "--project",
            "Proj",
            "--axiom-output",
            str(axiom_out),
            "--output",
            str(report_path),
        ],
    )
    axiom_audit.main()
    report_text = report_path.read_text(encoding="utf-8")
    assert "| Core | 1 | 1/0/0/0/0 | 0 | clean |" in report_text
    assert "stale-output" not in report_text
