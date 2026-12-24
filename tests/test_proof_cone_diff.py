#!/usr/bin/env python3
"""Unit tests for scripts/lean/proof_cone_diff.py (PROOF-LAW-4)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_LEAN = ROOT / "scripts" / "lean"
if str(SCRIPTS_LEAN) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_LEAN))

import proof_cone_diff  # noqa: E402


def _write_ndjson(path: Path, records: list[dict]) -> None:
    path.write_text(
        "\n".join(json.dumps(r) for r in records) + "\n",
        encoding="utf-8",
    )


def test_cone_diff_detects_bloat_and_deltas(tmp_path: Path) -> None:
    spec_path = tmp_path / "spec.ndjson"
    sub_path = tmp_path / "sub.ndjson"

    spec_records = [
        {"in": [1, 0, "Spec"]},
        {"in": [2, 1, "Statement"]},
        {"ie": {"id": 1}},
        {"ie": {"id": 2}},
        {"thm": {"name": 2}},
    ]
    sub_records = spec_records + [
        {"in": [3, 0, "Lean"]},
        {"in": [4, 3, "Omega"]},
        {"in": [5, 4, "simp"]},
        {"in": [6, 0, "Submission"]},
        {"in": [7, 6, "helper"]},
        {"in": [8, 7, "_f"]},
        {"in": [9, 6, "Finset"]},
        {"ie": {"id": 3}},
        {"ie": {"id": 4}},
        {"ie": {"id": 5}},
        {"ie": {"id": 6}},
        {"thm": {"name": 5}},
        {"def": {"name": 8}},
    ]

    _write_ndjson(spec_path, spec_records)
    _write_ndjson(sub_path, sub_records)

    diff = proof_cone_diff.compute_cone_diff(sub_path, spec_path, top_n=10)
    assert diff["delta"]["ie_delta"] == 4
    assert diff["delta"]["ie_ratio"] == 3.0
    assert diff["delta"]["in_delta"] == 7
    assert diff["delta"]["added_decls_count"] == 2
    assert diff["bloat_indicators"]["namespace_counts"]["Lean.Omega"] == 1
    assert diff["bloat_indicators"]["eq_compiler_aux_count"] == 1
    assert diff["bloat_indicators"]["eq_compiler_aux_sample"] == ["Submission.helper._f"]

    text = proof_cone_diff.format_report(diff)
    assert "PROOF-LAW-4" in text
    assert "3.00x spec floor" in text
    assert "Lean.Omega" in text


def test_cli_json_output(tmp_path: Path, capsys) -> None:
    spec_path = tmp_path / "spec.ndjson"
    sub_path = tmp_path / "sub.ndjson"
    _write_ndjson(spec_path, [{"in": [1, 0, "Spec"]}, {"ie": {"id": 1}}, {"thm": {"name": 1}}])
    _write_ndjson(sub_path, [{"in": [1, 0, "Spec"]}, {"ie": {"id": 1}}, {"thm": {"name": 1}}])

    rc = proof_cone_diff.main([str(sub_path), str(spec_path), "--json"])
    assert rc == 0
    captured = json.loads(capsys.readouterr().out)
    assert captured["delta"]["ie_delta"] == 0
    assert captured["delta"]["added_decls_count"] == 0
