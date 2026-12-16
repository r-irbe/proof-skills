"""Tests for scripts/lean/twinlit_pmu.py and altproof twinlit CLI.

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

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_LEAN = ROOT / "scripts" / "lean"
if str(SCRIPTS_LEAN) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_LEAN))

import twinlit_pmu  # noqa: E402
from altproof import cli as altproof_cli  # noqa: E402
from altproof import kernel_cost_harness  # noqa: E402


SAMPLE_BASELINE_LEAN = """
def sumNaive : Nat -> Nat
  | 0 => 0
  | n + 1 => sumNaive n + (n + 1)
"""

SAMPLE_FAST_LEAN = """
def sumAcc : Nat -> Nat -> Nat
  | 0, acc => acc
  | n + 1, acc => sumAcc n (acc + (n + 1))

def sumNaive (n : Nat) : Nat := sumAcc n 0
"""


def _require_lean_or_skip() -> str:
    lean_bin = twinlit_pmu.find_lean_binary()
    if lean_bin:
        return lean_bin
    if os.environ.get("PROOF_SKILLS_REQUIRE_LEAN") == "1":
        pytest.fail("PROOF_SKILLS_REQUIRE_LEAN=1 is set, but no lean binary was found")
    pytest.skip("lean binary not installed on PATH or ELAN_HOME")
    raise AssertionError("unreachable")


def test_calibration_math_and_promotion_verdicts():
    assert twinlit_pmu.twinlit_delta(1000, 400) == 600
    assert twinlit_pmu.min_of_n_interleaved([(100, 90), (110, 80), (105, 85)]) == (100, 80)
    assert twinlit_pmu.median_of_n_interleaved([(100, 90), (120, 80), (110, 85)]) == (110.0, 85.0)

    ok_aa, drift = twinlit_pmu.check_negative_control([(1000, 1005), (1010, 1002), (1020, 1018)], max_drift_pct=1.0)
    assert ok_aa is True
    assert drift == pytest.approx(0.2, rel=1e-6)

    bad_aa, bad_drift = twinlit_pmu.check_negative_control([(1000, 1050), (1010, 1060), (1020, 1070)], max_drift_pct=1.0)
    assert bad_aa is False
    assert bad_drift == pytest.approx(5.0, rel=1e-6)

    promo = twinlit_pmu.classify_promotion(
        [(1000, 900), (1020, 910), (1010, 905)],
        [(1000, 1002), (1010, 1008), (1005, 1004)],
        min_gain_pct=5.0,
        max_aa_drift_pct=1.0,
    )
    assert promo["verdict"] == "PROMOTE"
    assert promo["gain_pct"] == pytest.approx(10.0, rel=1e-6)

    no_gain = twinlit_pmu.classify_promotion(
        [(1000, 998), (1010, 1009), (1005, 1004)],
        [(1000, 1001), (1010, 1009), (1005, 1004)],
        min_gain_pct=1.0,
    )
    assert no_gain["verdict"] == "REJECT_NO_GAIN"

    drift_rej = twinlit_pmu.classify_promotion(
        [(1000, 800), (1010, 810), (1005, 805)],
        [(1000, 1050), (1010, 1060), (1005, 1055)],
        min_gain_pct=1.0,
        max_aa_drift_pct=1.0,
    )
    assert drift_rej["verdict"] == "REJECT_CONTROL_DRIFT"

    insufficient = twinlit_pmu.classify_promotion([(1000, 800)], [(1000, 1001)], min_samples=3)
    assert insufficient["verdict"] == "UNKNOWN_INSUFFICIENT_SAMPLES"

    frontier = twinlit_pmu.pareto_workload_frontier(
        [
            {"name": "a", "min_net": 100, "median_net": 120},
            {"name": "b", "min_net": 80, "median_net": 130},
            {"name": "c", "min_net": 110, "median_net": 140},  # dominated by a
            {"name": "d", "min_net": None, "median_net": 50},  # unknown dropped
        ],
        ["min_net", "median_net"],
    )
    assert [row["name"] for row in frontier] == ["a", "b"]


def test_parse_perf_csv_cases():
    valid_csv = (
        "# started on Thu Dec  3 10:00:00 2026\n"
        "\n"
        "619163233,,instructions:u,225243931,100.00,,\n"
    )
    assert twinlit_pmu.parse_perf_csv(valid_csv) == 619163233

    for bad in [
        "<not supported>,,instructions:u,0,100.00,,\n",
        "<not counted>,,instructions:u,0,100.00,,\n",
        "12345,,cycles:u,100,100.00,,\n",
        "not_a_number,,instructions:u,100,100.00,,\n",
        "",
    ]:
        with pytest.raises(twinlit_pmu.PerfUnavailableError):
            twinlit_pmu.parse_perf_csv(bad)


def test_probe_perf_instructions_mocked():
    with patch.object(twinlit_pmu, "find_perf_binary", return_value=None):
        ok, msg = twinlit_pmu.probe_perf_instructions()
        assert ok is False
        assert "not found" in msg

    class FakeProc:
        def __init__(self, rc: int, stderr: str = ""):
            self.returncode = rc
            self.stdout = ""
            self.stderr = stderr

    with patch.object(twinlit_pmu, "find_perf_binary", return_value="/usr/bin/perf"):
        with patch.object(twinlit_pmu.subprocess, "run", return_value=FakeProc(255, "perf_event_open EACCES")):
            ok, msg = twinlit_pmu.probe_perf_instructions()
            assert ok is False
            assert "EACCES" in msg

        def fake_run_ok(cmd, **kwargs):
            out_idx = cmd.index("-o") + 1
            Path(cmd[out_idx]).write_text("205144,,instructions:u,480590,100.00,,\n", encoding="utf-8")
            return FakeProc(0)

        with patch.object(twinlit_pmu.subprocess, "run", side_effect=fake_run_ok):
            ok, msg = twinlit_pmu.probe_perf_instructions()
            assert ok is True
            assert "supported (205144)" in msg


def test_run_twinlit_benchmark_interleaving_and_verdicts():
    slots = [
        twinlit_pmu.SlotSpec(slot="s0", expr="sumNaive 30", expected="465"),
        twinlit_pmu.SlotSpec(slot="s1", expr="sumNaive 40", expected="820"),
    ]
    call_log: list[str] = []

    def fake_measure(cmd: list[str], cwd: Path | None, timeout_sec: float) -> twinlit_pmu.CommandPmuSample:
        fpath = Path(cmd[-1])
        arm = fpath.parent.name
        is_real = fpath.name.endswith("_real.lean")
        slot_id = "s0" if "s0" in fpath.name else "s1"
        if is_real:
            call_log.append(f"{arm}:{slot_id}")
        base_twin = 500_000
        if arm == "baseline":
            net = 40_000 if slot_id == "s0" else 80_000
        else:
            net = 20_000 if slot_id == "s0" else 35_000
        instr = base_twin + net if is_real else base_twin
        return twinlit_pmu.CommandPmuSample(
            instructions_u=instr,
            wall_clock_sec=0.05,
            returncode=0,
            stdout="",
            stderr="",
            command=cmd,
        )

    report = twinlit_pmu.run_twinlit_benchmark(
        SAMPLE_BASELINE_LEAN,
        slots,
        variants={"fast": SAMPLE_FAST_LEAN},
        reps=3,
        min_gain_pct=5.0,
        max_aa_drift_pct=1.0,
        measure_fn=fake_measure,
    )

    assert report["schema"] == "proof-skills.twinlit-pmu.v1"
    assert report["status"] == "ok"
    assert report["aa_negative_control"]["passed"] is True
    assert report["aa_negative_control"]["drift_pct"] == pytest.approx(0.0)
    assert report["aa_negative_control"]["reason"] == "ok"
    assert report["aa_negative_control"]["diagnostic"] is None
    assert report["comparisons"]["fast"]["promotion"]["verdict"] == "PROMOTE"
    assert report["pareto_frontier"] == ["fast"]

    # Verify rotated interleaving order for (rep=0, slot=0), (rep=0, slot=1), (rep=1, slot=0)
    assert call_log[:9] == [
        "baseline:s0",
        "baseline:s0",  # baseline_aa reuses baseline files
        "fast:s0",
        "baseline:s1",  # shift=(0+1)%3=1 -> baseline_aa, fast, baseline
        "fast:s1",
        "baseline:s1",
        "baseline:s0",  # shift=(1+0)%3=1 -> baseline_aa, fast, baseline
        "fast:s0",
        "baseline:s0",
    ]

    # Identical-source A/A SHA-256 receipts match baseline
    for slot_name in ("s0", "s1"):
        b_slot = next(s for s in report["arms"]["baseline"]["slots"] if s["slot"] == slot_name)
        aa_slot = next(s for s in report["arms"]["baseline_aa"]["slots"] if s["slot"] == slot_name)
        assert b_slot["real_sha256"] == aa_slot["real_sha256"]
        assert b_slot["twinlit_sha256"] == aa_slot["twinlit_sha256"]


def test_cli_dry_run_and_fail_closed_when_pmu_unavailable(tmp_path: Path, capsys):
    base_file = tmp_path / "Base.lean"
    base_file.write_text(SAMPLE_BASELINE_LEAN, encoding="utf-8")

    rc_dry = twinlit_pmu.main(
        [
            "--baseline",
            str(base_file),
            "--slot",
            "sumNaive 10=55",
            "--dry-run",
            "--no-verify-lean",
            "--json",
        ]
    )
    assert rc_dry == 0
    dry_payload = json.loads(capsys.readouterr().out)
    assert dry_payload["schema"] == "proof-skills.twinlit-pmu.v1"
    assert dry_payload["status"] == "dry_run"
    assert dry_payload["arms"]["baseline"]["slots"]["slot_0"] == dry_payload["arms"]["baseline_aa"]["slots"]["slot_0"]

    with patch.object(twinlit_pmu, "probe_perf_instructions", return_value=(False, "PMU disabled in VM")):
        with patch.object(twinlit_pmu, "find_lean_binary", return_value="/usr/bin/lean"):
            rc_fail = twinlit_pmu.main(
                [
                    "--baseline",
                    str(base_file),
                    "--slot",
                    "sumNaive 10=55",
                    "--json",
                ]
            )
            assert rc_fail == 3
            err_payload = json.loads(capsys.readouterr().out)
            assert err_payload["status"] == "pmu_unavailable"
            assert "PMU disabled" in err_payload["error"]

    # altproof CLI integration
    rc_probe = altproof_cli.main(["twinlit", "--probe", "--json"])
    assert rc_probe == 0
    probe_payload = json.loads(capsys.readouterr().out)
    assert probe_payload["schema"] == "proof-skills.twinlit-pmu.v1"


def test_lean_dry_run_verify_compiles():
    lean_bin = _require_lean_or_skip()
    report = kernel_cost_harness.measure_twinlit_differential(
        SAMPLE_BASELINE_LEAN,
        [("s20", "sumNaive 20", "210")],
        variants={"fast": SAMPLE_FAST_LEAN},
        dry_run=True,
        verify_lean=True,
    )
    assert report["status"] == "dry_run"
    assert report["lean_verified"] is True
    assert lean_bin


def test_live_perf_stat_instructions_lean_integration(tmp_path: Path):
    _require_lean_or_skip()
    perf_ok, reason = twinlit_pmu.probe_perf_instructions()
    if not perf_ok:
        pytest.skip(f"perf instructions:u unavailable on host: {reason}")

    base_file = tmp_path / "Base.lean"
    fast_file = tmp_path / "Fast.lean"
    out_json = tmp_path / "report.json"
    base_file.write_text(SAMPLE_BASELINE_LEAN, encoding="utf-8")
    fast_file.write_text(SAMPLE_FAST_LEAN, encoding="utf-8")

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_LEAN / "twinlit_pmu.py"),
            "--baseline",
            str(base_file),
            "--variant",
            f"fast={fast_file}",
            "--slot",
            "sumNaive 60=1830",
            "--reps",
            "3",
            "--json",
            "--out",
            str(out_json),
        ],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert proc.returncode == 0, f"stderr={proc.stderr}\nstdout={proc.stdout}"
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert payload["schema"] == "proof-skills.twinlit-pmu.v1"
    assert payload["status"] == "ok"
    base_slot = payload["arms"]["baseline"]["slots"][0]
    assert base_slot["min_real"] > base_slot["min_twinlit"]
    assert base_slot["min_net_real_minus_twinlit"] > 0
    assert payload["aa_negative_control"]["drift_pct"] is not None


def test_run_twinlit_benchmark_rejects_duplicate_and_empty_slot_names():
    dup_slots = [
        twinlit_pmu.SlotSpec(slot="dup", expr="sumNaive 10", expected="55"),
        twinlit_pmu.SlotSpec(slot="dup", expr="sumNaive 11", expected="66"),
    ]
    with pytest.raises(ValueError, match="duplicate slot name: dup"):
        twinlit_pmu.run_twinlit_benchmark(
            SAMPLE_BASELINE_LEAN,
            dup_slots,
            dry_run=True,
            verify_lean=False,
        )

    def fail_if_called(cmd: list[str], cwd: Path | None, timeout_sec: float) -> twinlit_pmu.CommandPmuSample:
        raise AssertionError("measure_fn should not be called on duplicate slots")

    with pytest.raises(ValueError, match="duplicate slot name: dup"):
        twinlit_pmu.run_twinlit_benchmark(
            SAMPLE_BASELINE_LEAN,
            dup_slots,
            dry_run=False,
            measure_fn=fail_if_called,
            lean_bin="/usr/bin/lean",
        )

    with pytest.raises(ValueError, match="non-empty"):
        twinlit_pmu.run_twinlit_benchmark(
            SAMPLE_BASELINE_LEAN,
            [twinlit_pmu.SlotSpec(slot="   ", expr="sumNaive 10", expected="55")],
            dry_run=True,
            verify_lean=False,
        )

    with pytest.raises(ValueError, match="leading or trailing whitespace"):
        twinlit_pmu.run_twinlit_benchmark(
            SAMPLE_BASELINE_LEAN,
            [twinlit_pmu.SlotSpec(slot=" padded ", expr="sumNaive 10", expected="55")],
            dry_run=True,
            verify_lean=False,
        )


def test_cli_duplicate_slots_exit_2_json_error(tmp_path: Path, capsys):
    base_file = tmp_path / "Base.lean"
    base_file.write_text(SAMPLE_BASELINE_LEAN, encoding="utf-8")

    # Case A: two --slot flags with same name in --dry-run
    rc_a = twinlit_pmu.main(
        [
            "--baseline",
            str(base_file),
            "--slot",
            "dup::sumNaive 10=55",
            "--slot",
            "dup::sumNaive 11=66",
            "--dry-run",
            "--no-verify-lean",
            "--json",
        ]
    )
    assert rc_a == 2
    payload_a = json.loads(capsys.readouterr().out)
    assert payload_a["status"] == "error"
    assert "duplicate slot name: dup" in payload_a["error"]

    # Case B: two --slot flags with same name in non-dry-run with --out
    out_b = tmp_path / "err_b.json"
    with patch.object(twinlit_pmu, "probe_perf_instructions", return_value=(True, "mock")):
        with patch.object(twinlit_pmu, "find_lean_binary", return_value="/usr/bin/lean"):
            rc_b = twinlit_pmu.main(
                [
                    "--baseline",
                    str(base_file),
                    "--slot",
                    "dup::sumNaive 10=55",
                    "--slot",
                    "dup::sumNaive 11=66",
                    "--json",
                    "--out",
                    str(out_b),
                ]
            )
    assert rc_b == 2
    payload_b = json.loads(capsys.readouterr().out)
    assert payload_b["status"] == "error"
    assert "duplicate slot name: dup" in payload_b["error"]
    assert json.loads(out_b.read_text(encoding="utf-8")) == payload_b

    # Case C: --slots-json with duplicate slot names
    slots_dup = tmp_path / "slots_dup.json"
    slots_dup.write_text(
        json.dumps(
            [
                {"slot": "dup_json", "expr": "sumNaive 10", "expected": "55"},
                {"slot": "dup_json", "expr": "sumNaive 11", "expected": "66"},
            ]
        ),
        encoding="utf-8",
    )
    rc_c = twinlit_pmu.main(
        [
            "--baseline",
            str(base_file),
            "--slots-json",
            str(slots_dup),
            "--dry-run",
            "--no-verify-lean",
            "--json",
        ]
    )
    assert rc_c == 2
    payload_c = json.loads(capsys.readouterr().out)
    assert payload_c["status"] == "error"
    assert "dup_json" in payload_c["error"]

    # Case D: --slots-json + --slot auto-name collision on slot_1
    slots_col = tmp_path / "slots_col.json"
    slots_col.write_text(
        json.dumps([{"slot": "slot_1", "expr": "sumNaive 10", "expected": "55"}]),
        encoding="utf-8",
    )
    rc_d = twinlit_pmu.main(
        [
            "--baseline",
            str(base_file),
            "--slots-json",
            str(slots_col),
            "--slot",
            "sumNaive 20=210",
            "--dry-run",
            "--no-verify-lean",
            "--json",
        ]
    )
    assert rc_d == 2
    payload_d = json.loads(capsys.readouterr().out)
    assert payload_d["status"] == "error"
    assert "slot_1" in payload_d["error"]


def test_cli_auto_slot_numbering_sequential(tmp_path: Path, capsys):
    base_file = tmp_path / "Base.lean"
    base_file.write_text(SAMPLE_BASELINE_LEAN, encoding="utf-8")

    rc_1 = twinlit_pmu.main(
        [
            "--baseline",
            str(base_file),
            "--slot",
            "sumNaive 10=55",
            "--slot",
            "sumNaive 11=66",
            "--slot",
            "sumNaive 12=78",
            "--dry-run",
            "--no-verify-lean",
            "--json",
        ]
    )
    assert rc_1 == 0
    payload_1 = json.loads(capsys.readouterr().out)
    assert [s["slot"] for s in payload_1["slots"]] == ["slot_0", "slot_1", "slot_2"]

    slots_json = tmp_path / "slots_seq.json"
    slots_json.write_text(
        json.dumps(
            [
                {"expr": "sumNaive 10", "expected": "55"},
                {"slot": "custom_a", "expr": "sumNaive 11", "expected": "66"},
            ]
        ),
        encoding="utf-8",
    )
    rc_2 = twinlit_pmu.main(
        [
            "--baseline",
            str(base_file),
            "--slots-json",
            str(slots_json),
            "--slot",
            "sumNaive 12=78",
            "--slot",
            "sumNaive 13=91",
            "--dry-run",
            "--no-verify-lean",
            "--json",
        ]
    )
    assert rc_2 == 0
    payload_2 = json.loads(capsys.readouterr().out)
    assert [s["slot"] for s in payload_2["slots"]] == ["slot_0", "custom_a", "slot_2", "slot_3"]


def test_negative_net_aa_control_stays_strict_with_diagnostic():
    assert twinlit_pmu.check_negative_control([(-100, -100), (-100, -100), (-100, -100)]) == (
        False,
        float("inf"),
    )
    assert twinlit_pmu.check_negative_control([(0, 0), (0, 0), (0, 0)]) == (
        False,
        float("inf"),
    )

    def fake_triv_measure(cmd: list[str], cwd: Path | None, timeout_sec: float) -> twinlit_pmu.CommandPmuSample:
        fpath = Path(cmd[-1])
        is_real = fpath.name.endswith("_real.lean")
        instr = 500_000 if is_real else 600_000
        return twinlit_pmu.CommandPmuSample(
            instructions_u=instr,
            wall_clock_sec=0.01,
            returncode=0,
            stdout="",
            stderr="",
            command=cmd,
        )

    report = twinlit_pmu.run_twinlit_benchmark(
        SAMPLE_BASELINE_LEAN,
        [twinlit_pmu.SlotSpec(slot="triv", expr="1 + 1", expected="2")],
        variants={"ident": SAMPLE_BASELINE_LEAN},
        reps=3,
        measure_fn=fake_triv_measure,
    )
    assert report["status"] == "ok"
    assert report["arms"]["baseline"]["total_min_net_real_minus_twinlit"] == -100_000
    assert report["aa_negative_control"]["passed"] is False
    assert report["aa_negative_control"]["drift_pct"] is None
    assert report["aa_negative_control"]["reason"] == "non_positive_baseline_net"
    diag = report["aa_negative_control"]["diagnostic"]
    assert isinstance(diag, str) and "<= 0" in diag
    assert report["comparisons"]["ident"]["promotion"]["verdict"] == "REJECT_CONTROL_DRIFT"
    summary_text = twinlit_pmu._render_text_summary(report)
    assert "non_positive_baseline_net" in summary_text
    assert "diagnostic:" in summary_text
