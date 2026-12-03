"""Unit and Lean kernel integration tests for scripts/lean/export_cone_gate.py.

Scoped Unicode policy (INV-001; pure ASCII).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_LEAN = ROOT / "scripts" / "lean"
if str(SCRIPTS_LEAN) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_LEAN))

import export_cone_gate  # noqa: E402


def _require_lean_or_skip() -> str:
    lean_bin = export_cone_gate.find_lean_binary()
    if lean_bin:
        return lean_bin
    if os.environ.get("PROOF_SKILLS_REQUIRE_LEAN") == "1":
        pytest.fail("PROOF_SKILLS_REQUIRE_LEAN=1 is set, but no lean binary was found")
    pytest.skip("lean binary not installed on PATH or ELAN_HOME")
    raise AssertionError("unreachable")


def test_static_detects_sorry_axiom_and_vacuity_patterns(tmp_path: Path):
    bad = tmp_path / "BadStatic.lean"
    bad.write_text(
        "\n".join(
            [
                "axiom sneakyAxiom : Prop",
                "theorem t_sorry : 1 = 1 := by sorry",
                "theorem t_echo (h : 1 < 2) : 1 < 2 := by exact h",
                "theorem t_refl (n : Nat) : n = n := by rfl",
                "theorem t_nonneg (n : Nat) : n >= 0 := by omega",
                "theorem t_sub (a b : Nat) : a - b <= a := by omega",
                "theorem t_true : True := by trivial",
                "theorem t_false_elim (h : False) : 2 = 3 := False.elim h",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    res = export_cone_gate.run_gate(source=bad, no_lean=True)
    assert res["passed"] is False
    codes = {f["code"] for f in res["findings"]}
    assert "CUSTOM_SOURCE_AXIOM" in codes
    assert "BANNED_SORRY" in codes
    assert "HYPOTHESIS_ECHO" in codes
    assert "REFLEXIVE_TAUTOLOGY" in codes
    assert "NAT_NONNEG_TRIVIALITY" in codes
    assert "NAT_SUB_UNGUARDED" in codes
    assert "TRUTH_STUB" in codes
    assert "VACUOUS_PROOF" in codes


def test_witness_requirement_and_strict_mode_and_expected_axioms(tmp_path: Path, capsys):
    src = tmp_path / "NeedsWitness.lean"
    src.write_text(
        "\n".join(
            [
                "axiom allowedAx : Nat -> Nat",
                "theorem prop_with_hyp (x : Nat) (h : 0 < x) : 0 < x + 1 := by omega",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    allow_file = tmp_path / "expected.json"
    allow_file.write_text(json.dumps(["allowedAx"]), encoding="utf-8")
    out_md = tmp_path / "gate_report.md"

    # Without --strict or --require-witness, WITNESS_MISSING is advisory warning (exit 0)
    rc_warn = export_cone_gate.main(
        [
            "--source",
            str(src),
            "--expected-axioms",
            str(allow_file),
            "--no-lean",
            "--output",
            str(out_md),
            "--json",
        ]
    )
    assert rc_warn == 0
    payload_warn = json.loads(capsys.readouterr().out)
    assert payload_warn["schema"] == "proof-skills.export-cone-gate.v1"
    assert payload_warn["warning_count"] >= 1
    assert any(f["code"] == "WITNESS_MISSING" for f in payload_warn["findings"])
    assert out_md.is_file()
    assert "WITNESS_MISSING" in out_md.read_text(encoding="utf-8")

    # With --require-witness (or --strict), WITNESS_MISSING fails with exit 1
    rc_req = export_cone_gate.main(
        [
            "--source",
            str(src),
            "--expected-axioms",
            str(allow_file),
            "--no-lean",
            "--require-witness",
        ]
    )
    assert rc_req == 1
    _ = capsys.readouterr()

    rc_strict = export_cone_gate.main(
        [
            "--source",
            str(src),
            "--expected-axioms",
            str(allow_file),
            "--no-lean",
            "--strict",
        ]
    )
    assert rc_strict == 1
    _ = capsys.readouterr()

    # --require-lean exits 2 when lean binary is unavailable
    with patch.object(export_cone_gate, "find_lean_binary", return_value=None):
        rc_missing = export_cone_gate.main(["--source", str(src), "--require-lean", "--json"])
        assert rc_missing == 2
        _ = capsys.readouterr()


def test_evaluate_kernel_report_mocked_edge_cases():
    mock_probe = {
        "leanVersion": "4.34.1",
        "elaborationOk": True,
        "messages": [],
        "declaredAxioms": ["MyMod.customAx"],
        "deadDecls": ["MyMod.unusedHelper"],
        "csimpTheorems": [],
        "roots": [
            {
                "name": "MyMod.runtimeFn",
                "role": "runtime",
                "found": True,
                "kind": "def",
                "exportConeSize": 10,
                "exportCone": ["MyMod.runtimeFn", "sorryAx", "MyMod.customAx", "Classical.choice"],
                "runtimeConeSize": 5,
                "axioms": ["sorryAx", "MyMod.customAx", "Classical.choice"],
                "propInRuntimeCone": ["MyMod.helperProof", "Classical.choice"],
                "unusedBinders": [],
                "emptyDomainBinders": [],
                "isTrueConclusion": False,
            },
            {
                "name": "MyMod.badThm",
                "role": "proof",
                "found": True,
                "kind": "thm",
                "exportConeSize": 4,
                "exportCone": ["MyMod.badThm"],
                "runtimeConeSize": 4,
                "axioms": [],
                "propInRuntimeCone": [],
                "unusedBinders": ["unused"],
                "emptyDomainBinders": ["hEmpty"],
                "isTrueConclusion": True,
            },
        ],
    }
    findings = export_cone_gate.evaluate_kernel_report(
        mock_probe,
        label="MyMod.lean",
        expected_axioms=set(),
        check_dead_decls=True,
    )
    codes = {f.code for f in findings}
    assert {
        "KERNEL_DECLARED_AXIOM",
        "FORBIDDEN_AXIOM",
        "UNEXPECTED_AXIOM",
        "PROP_IN_RUNTIME_CONE",
        "CLASSICAL_CHOICE_WITHOUT_CSIMP",
        "KERNEL_TRUE_CONCLUSION",
        "EMPTY_DOMAIN_BINDER",
        "KERNEL_UNUSED_BINDER",
        "DEAD_DECLARATION",
    }.issubset(codes)


def test_kernel_clean_theorem_exemplar():
    _require_lean_or_skip()
    exemplar = ROOT / "templates" / "core" / "examples" / "Template_Theorem_Exemplar.lean"
    res = export_cone_gate.run_gate(
        source=exemplar,
        require_witness=True,
        require_lean=True,
    )
    assert res["passed"] is True, res
    assert res["kernel_status"] == "executed"
    assert res["blocking_count"] == 0
    assert res["warning_count"] == 0


def test_kernel_clean_computable_twin_csimp_exemplar():
    _require_lean_or_skip()
    exemplar = ROOT / "templates" / "core" / "examples" / "Template_ComputableTwin_Csimp.lean"
    res = export_cone_gate.run_gate(
        source=exemplar,
        runtime_roots=["ExampleProject.ComputableTwin.triangularFast"],
        proof_roots=["ExampleProject.ComputableTwin.triangularSpec_eq_fast"],
        require_lean=True,
    )
    assert res["passed"] is True, res
    assert res["kernel_status"] == "executed"
    assert res["blocking_count"] == 0
    probe = res["kernel_reports"][0]["report"]
    assert len(probe["csimpTheorems"]) == 1
    assert probe["csimpTheorems"][0]["theorem"] == "ExampleProject.ComputableTwin.triangularSpec_csimp"
    fast_root = next(r for r in probe["roots"] if r["name"] == "ExampleProject.ComputableTwin.triangularFast")
    assert fast_root["propInRuntimeCone"] == []


def test_kernel_catches_transitive_axiom_contamination(tmp_path: Path):
    _require_lean_or_skip()
    src = tmp_path / "TransitiveAx.lean"
    src.write_text(
        "\n".join(
            [
                "set_option autoImplicit false",
                "axiom hiddenAx : 2 + 2 = 4",
                "theorem helper : 2 + 2 = 4 := hiddenAx",
                "theorem target : 2 + 2 = 4 := helper",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    res = export_cone_gate.run_gate(
        source=src,
        proof_roots=["target"],
        require_lean=True,
    )
    assert res["passed"] is False
    codes = {f["code"] for f in res["findings"]}
    assert "UNEXPECTED_AXIOM" in codes
    assert any(
        f["code"] == "UNEXPECTED_AXIOM" and f["declaration"] == "target" and "hiddenAx" in f["message"]
        for f in res["findings"]
    )


def test_kernel_catches_runtime_prop_leakage(tmp_path: Path):
    _require_lean_or_skip()
    src = tmp_path / "PropLeak.lean"
    src.write_text(
        "\n".join(
            [
                "set_option autoImplicit false",
                "theorem helperProof : 1 + 1 = 2 := rfl",
                "def badRuntime (n : Nat) : Nat :=",
                "  let _ := helperProof",
                "  n + 1",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    res = export_cone_gate.run_gate(
        source=src,
        runtime_roots=["badRuntime"],
        require_lean=True,
    )
    assert res["passed"] is False
    assert any(
        f["code"] == "PROP_IN_RUNTIME_CONE" and "helperProof" in f["message"]
        for f in res["findings"]
    )


def test_kernel_catches_unused_binder_empty_domain_and_dead_decl(tmp_path: Path):
    _require_lean_or_skip()
    src = tmp_path / "KernelVacuity.lean"
    src.write_text(
        "\n".join(
            [
                "set_option autoImplicit false",
                "def liveImpl (n : Nat) : Nat := n + 1",
                "def deadHelper (n : Nat) : Nat := n + 2",
                "theorem unusedArgThm (x : Nat) (h : x > 0) (unused : Nat) : x > 0 := h",
                "theorem emptyDomThm (h : Empty) : 1 = 2 := Empty.elim h",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    res = export_cone_gate.run_gate(
        source=src,
        runtime_roots=["liveImpl"],
        proof_roots=["unusedArgThm", "emptyDomThm"],
        check_dead_decls=True,
        require_lean=True,
    )
    assert res["passed"] is False
    codes = {f["code"] for f in res["findings"]}
    assert "KERNEL_UNUSED_BINDER" in codes
    assert "EMPTY_DOMAIN_BINDER" in codes
    assert "DEAD_DECLARATION" in codes
    assert any(
        f["code"] == "DEAD_DECLARATION" and f["declaration"] == "deadHelper"
        for f in res["findings"]
    )


def test_kernel_computable_decidable_if_and_prop_leak_distinction(tmp_path: Path):
    _require_lean_or_skip()
    clean = tmp_path / "ComputableIf.lean"
    clean.write_text(
        "\n".join(
            [
                "set_option autoImplicit false",
                "def fastShift (n : Nat) : Nat := if n < 10 then n >>> 1 else n + 1",
                "def fastLe (x y : Nat) : Nat := if x <= y then y else x",
                "def fastEq (x y : Nat) : Nat := if x = y then 1 else 0",
                "def fastBoolIf (b : Bool) (x y : Nat) : Nat := if b then x else y",
                "def fastDite (x y : Nat) : Nat := if _h : x < y then y - x else 0",
                "def fastDecide (x y : Nat) : Bool := decide (x < y)",
                "def fastAnd (a b : Nat) : Nat := if a <= 10 /\\ b <= 10 then a + b else 0",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    roots = [
        "fastShift",
        "fastLe",
        "fastEq",
        "fastBoolIf",
        "fastDite",
        "fastDecide",
        "fastAnd",
    ]
    res_clean = export_cone_gate.run_gate(
        source=clean,
        runtime_roots=roots,
        require_lean=True,
    )
    assert res_clean["passed"] is True, res_clean
    assert res_clean["blocking_count"] == 0
    probe_roots = res_clean["kernel_reports"][0]["report"]["roots"]
    assert len(probe_roots) == len(roots)
    for r in probe_roots:
        assert r["found"] is True
        assert r["propInRuntimeCone"] == [], r

    leaky = tmp_path / "LeakyIf.lean"
    leaky.write_text(
        "\n".join(
            [
                "set_option autoImplicit false",
                "theorem helperProof : 1 + 1 = 2 := rfl",
                "def leakInsideIf (n : Nat) : Nat :=",
                "  if n < 10 then",
                "    have _ := helperProof",
                "    n",
                "  else n + 1",
                "noncomputable def badClassical (p : Prop) : Nat :=",
                "  @ite Nat p (Classical.propDecidable p) 1 0",
                "def badUserDec (n : Nat) : Decidable (n < 10) :=",
                "  let _ := helperProof",
                "  inferInstanceAs (Decidable (n < 10))",
                "def badWithUserDec (n : Nat) : Nat :=",
                "  @ite Nat (n < 10) (badUserDec n) 1 0",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    res_leaky = export_cone_gate.run_gate(
        source=leaky,
        runtime_roots=["leakInsideIf", "badClassical", "badWithUserDec"],
        require_lean=True,
    )
    assert res_leaky["passed"] is False
    findings = res_leaky["findings"]
    assert any(
        f["code"] == "PROP_IN_RUNTIME_CONE"
        and f["declaration"] == "leakInsideIf"
        and "helperProof" in f["message"]
        for f in findings
    )
    assert any(
        f["code"] == "CLASSICAL_CHOICE_WITHOUT_CSIMP"
        and f["declaration"] == "badClassical"
        for f in findings
    )
    assert any(
        f["code"] == "PROP_IN_RUNTIME_CONE"
        and f["declaration"] == "badClassical"
        and "Classical." in f["message"]
        for f in findings
    )
    bad_classical_root = next(
        r
        for r in res_leaky["kernel_reports"][0]["report"]["roots"]
        if r["name"] == "badClassical"
    )
    assert "Classical.choice" in bad_classical_root["propInRuntimeCone"]
    assert any(
        f["code"] == "PROP_IN_RUNTIME_CONE"
        and f["declaration"] == "badWithUserDec"
        and "helperProof" in f["message"]
        for f in findings
    )


def test_witness_bypass_regressions_rejected(tmp_path: Path):
    base_thm = "theorem prop_with_hyp (x : Nat) (h : 0 < x) : 0 < x + 1 := by omega"
    bypass_cases = [
        (
            "line_comment",
            f"{base_thm}\n-- theorem prop_with_hyp_nonvacuous : Exists (fun x : Nat => 0 < x) := Exists.intro 1 (by decide)\n",
        ),
        (
            "block_comment",
            f"{base_thm}\n/- theorem prop_with_hyp_nonvacuous : \u2203 x : Nat, 0 < x := \u27e81, by decide\u27e9 -/\n",
        ),
        (
            "nested_comment",
            f"{base_thm}\n/- outer /- theorem prop_with_hyp_nonvacuous : Exists (fun x : Nat => 0 < x) := sorry -/ -/\n",
        ),
        (
            "string_literal",
            f'{base_thm}\ndef decoy : String := "theorem prop_with_hyp_nonvacuous : Exists (fun x : Nat => 0 < x)"\n',
        ),
        (
            "unrelated_existential",
            f"{base_thm}\ntheorem other_existential : Exists (fun x : Nat => 0 < x) := Exists.intro 1 (by decide)\n",
        ),
    ]
    for label, content in bypass_cases:
        src = tmp_path / f"Bypass_{label}.lean"
        src.write_text(content, encoding="utf-8")
        res = export_cone_gate.run_gate(source=src, require_witness=True, no_lean=True)
        assert res["passed"] is False, f"{label} unexpectedly passed"
        assert any(
            f["code"] == "WITNESS_MISSING" and f["declaration"] == "prop_with_hyp"
            for f in res["findings"]
        ), f"{label} missing WITNESS_MISSING"

    valid = tmp_path / "ValidWitness.lean"
    valid.write_text(
        "\n".join(
            [
                base_thm,
                "theorem prop_with_hyp_nonvacuous : Exists (fun x : Nat => 0 < x) := Exists.intro 1 (by decide)",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    res_valid = export_cone_gate.run_gate(source=valid, require_witness=True, no_lean=True)
    assert res_valid["passed"] is True, res_valid
    assert res_valid["blocking_count"] == 0


def test_timeout_returns_clean_error_json(tmp_path: Path, capsys):
    src = tmp_path / "TimeoutSrc.lean"
    src.write_text("def idNat (n : Nat) : Nat := n\n", encoding="utf-8")
    with patch.object(export_cone_gate, "find_lean_binary", return_value="/usr/bin/lean"):
        with patch.object(
            export_cone_gate.subprocess,
            "run",
            side_effect=subprocess.TimeoutExpired(cmd=["lean"], timeout=1.5),
        ):
            rc = export_cone_gate.main(
                ["--source", str(src), "--require-lean", "--timeout-sec", "1.5", "--json"]
            )
    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["schema"] == "proof-skills.export-cone-gate.v1"
    assert payload["passed"] is False
    assert "timed out" in payload["error"]


def test_multifile_lean_dir_explicit_roots(tmp_path: Path, capsys):
    _require_lean_or_skip()
    lean_dir = tmp_path / "pkg"
    lean_dir.mkdir()
    (lean_dir / "A.lean").write_text(
        "set_option autoImplicit false\ndef fastA (n : Nat) : Nat := if n < 10 then n >>> 1 else n + 1\n",
        encoding="utf-8",
    )
    (lean_dir / "B.lean").write_text(
        "set_option autoImplicit false\ntheorem thmB : 2 + 2 = 4 := rfl\n",
        encoding="utf-8",
    )

    rc_ok = export_cone_gate.main(
        ["--lean-dir", str(lean_dir), "--runtime-root", "fastA", "--require-lean", "--json"]
    )
    assert rc_ok == 0
    ok_payload = json.loads(capsys.readouterr().out)
    assert ok_payload["passed"] is True
    assert ok_payload["blocking_count"] == 0
    assert len(ok_payload["files_checked"]) == 2

    rc_missing = export_cone_gate.main(
        ["--lean-dir", str(lean_dir), "--runtime-root", "nonexistent", "--require-lean", "--json"]
    )
    assert rc_missing == 1
    miss_payload = json.loads(capsys.readouterr().out)
    assert miss_payload["passed"] is False
    missing_findings = [
        f
        for f in miss_payload["findings"]
        if f["code"] == "ROOT_NOT_FOUND" and f["declaration"] == "nonexistent"
    ]
    assert len(missing_findings) == 1
