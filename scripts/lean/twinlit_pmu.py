#!/usr/bin/env python3
"""Executable twinlit differential PMU harness for Lean 4.

Measures userspace CPU instructions (`perf stat -e instructions:u`) for pairs
of Lean files:
  - real:    theorem ... : (<expr>) = (<expected>) := rfl
  - twinlit: theorem ... : And ((<expr>) = (<expr>)) ((<expected>) = (<expected>)) := And.intro rfl rfl

Subtracting `twinlit` cancels startup, import loading, and literal parsing
overhead. Measurements run in rotated interleaved order across `(rep, slot)`
with an identical-source A/A negative control (`baseline_aa`).

Scoped Unicode policy (INV-001; pure ASCII).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

SCHEMA_VERSION = "proof-skills.twinlit-pmu.v1"
DEFAULT_EVENT = "instructions:u"


class PerfUnavailableError(RuntimeError):
    """Raised when Linux perf PMU instruction counting is unavailable."""


class LeanInvocationError(RuntimeError):
    """Raised when Lean compilation or resolution fails."""


@dataclass(frozen=True)
class CommandPmuSample:
    """Measured PMU instruction count and wall clock for one command run."""

    instructions_u: int
    wall_clock_sec: float
    returncode: int
    stdout: str
    stderr: str
    command: list[str]


@dataclass(frozen=True)
class SlotSpec:
    """One differential benchmark slot (`expr` vs `expected`)."""

    slot: str
    expr: str
    expected: str
    group: str = "default"


def twinlit_delta(real_instr: int, twinlit_instr: int) -> int:
    """Return `real_instr - twinlit_instr` to cancel startup and parsing."""
    return int(real_instr) - int(twinlit_instr)


def min_of_n_interleaved(pairs: Sequence[tuple[int, int]]) -> tuple[int, int]:
    """Return `(min(incumbents), min(candidates))` from interleaved `(incumbent, candidate)` counts."""
    if not pairs:
        raise ValueError("pairs must be non-empty")
    return min(int(a) for a, _ in pairs), min(int(b) for _, b in pairs)


def median_of_n_interleaved(pairs: Sequence[tuple[int, int]]) -> tuple[float, float]:
    """Return `(median(incumbents), median(candidates))` from interleaved pairs."""
    if not pairs:
        raise ValueError("pairs must be non-empty")
    return (
        float(statistics.median(int(a) for a, _ in pairs)),
        float(statistics.median(int(b) for _, b in pairs)),
    )


def check_negative_control(
    aa_deltas: Sequence[tuple[int, int]],
    max_drift_pct: float = 1.0,
) -> tuple[bool, float]:
    """Validate an A/A negative control pair sequence within `max_drift_pct`."""
    if not aa_deltas:
        return False, float("inf")
    min_a, min_b = min_of_n_interleaved(aa_deltas)
    if min_a <= 0:
        return False, float("inf")
    drift_pct = abs(min_a - min_b) / float(min_a) * 100.0
    return drift_pct <= max_drift_pct, drift_pct


def pareto_workload_frontier(
    candidates: Sequence[dict[str, Any]],
    cost_keys: Sequence[str],
) -> list[dict[str, Any]]:
    """Return non-dominated candidates across `cost_keys`, ignoring missing/None costs."""
    if not cost_keys:
        raise ValueError("cost_keys must be non-empty")
    known: list[dict[str, Any]] = [
        c for c in candidates if all(k in c and c[k] is not None for k in cost_keys)
    ]
    frontier: list[dict[str, Any]] = []
    for cand in known:
        dominated = False
        for other in known:
            if other is cand:
                continue
            le_all = all(other[k] <= cand[k] for k in cost_keys)
            lt_any = any(other[k] < cand[k] for k in cost_keys)
            if le_all and lt_any:
                dominated = True
                break
        if not dominated:
            frontier.append(cand)
    return frontier


def classify_promotion(
    incumbent_pairs: Sequence[tuple[int, int]],
    aa_pairs: Sequence[tuple[int, int]],
    min_gain_pct: float = 0.5,
    max_aa_drift_pct: float = 1.0,
    min_samples: int = 3,
) -> dict[str, Any]:
    """Classify a candidate as `PROMOTE`, `REJECT_NO_GAIN`, `REJECT_CONTROL_DRIFT`, or `UNKNOWN_INSUFFICIENT_SAMPLES`."""
    if len(incumbent_pairs) < min_samples or len(aa_pairs) < min_samples:
        return {
            "verdict": "UNKNOWN_INSUFFICIENT_SAMPLES",
            "samples": len(incumbent_pairs),
            "aa_samples": len(aa_pairs),
            "gain_pct": None,
            "aa_drift_pct": None,
        }

    aa_ok, aa_drift_pct = check_negative_control(aa_pairs, max_drift_pct=max_aa_drift_pct)
    min_inc, min_cand = min_of_n_interleaved(incumbent_pairs)
    gain_pct = ((min_inc - min_cand) / float(min_inc) * 100.0) if min_inc > 0 else 0.0

    if not aa_ok:
        verdict = "REJECT_CONTROL_DRIFT"
    elif gain_pct >= min_gain_pct:
        verdict = "PROMOTE"
    else:
        verdict = "REJECT_NO_GAIN"

    return {
        "verdict": verdict,
        "min_incumbent": min_inc,
        "min_candidate": min_cand,
        "gain_pct": gain_pct,
        "aa_drift_pct": aa_drift_pct,
    }


def parse_perf_csv(csv_text: str, event: str = DEFAULT_EVENT) -> int:
    """Parse `perf stat -x ,` CSV output and extract integer count for `event`."""
    for raw_line in csv_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [part.strip() for part in line.split(",")]
        if len(parts) < 3:
            continue
        val_str, _, ev_name = parts[0], parts[1], parts[2]
        if ev_name != event and not ev_name.startswith(event + ":"):
            continue
        lower_val = val_str.lower()
        if not val_str or lower_val.startswith("<not "):
            raise PerfUnavailableError(f"perf event {event} unavailable: {val_str or 'empty'}")
        cleaned = val_str.replace(",", "").replace("_", "")
        if not cleaned.isdigit():
            raise PerfUnavailableError(f"non-numeric perf count for {event}: {val_str!r}")
        return int(cleaned)
    raise PerfUnavailableError(f"event {event} not found in perf CSV output")


def find_perf_binary(perf_bin: str | None = None) -> str | None:
    """Locate the `perf` executable."""
    if perf_bin:
        candidate = Path(perf_bin)
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
        resolved = shutil.which(perf_bin)
        if resolved:
            return resolved
        return None
    return shutil.which("perf")


def find_lean_binary(lean_bin: str | None = None) -> str | None:
    """Locate `lean` on PATH or under ELAN_HOME."""
    if lean_bin:
        candidate = Path(lean_bin)
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
        return shutil.which(lean_bin)
    found = shutil.which("lean")
    if found:
        return found
    elan_home = Path(os.environ.get("ELAN_HOME", str(Path.home() / ".elan")))
    candidates = [
        elan_home / "toolchains" / "leanprover--lean4---v4.34.1" / "bin" / "lean",
        elan_home / "bin" / "lean",
    ]
    for cand in candidates:
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)
    return None


def find_lake_binary(lake_bin: str | None = None) -> str | None:
    """Locate `lake` on PATH or under ELAN_HOME."""
    if lake_bin:
        candidate = Path(lake_bin)
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
        return shutil.which(lake_bin)
    found = shutil.which("lake")
    if found:
        return found
    elan_home = Path(os.environ.get("ELAN_HOME", str(Path.home() / ".elan")))
    cand = elan_home / "bin" / "lake"
    if cand.is_file() and os.access(cand, os.X_OK):
        return str(cand)
    return None


def probe_perf_instructions(perf_bin: str | None = None) -> tuple[bool, str]:
    """Check whether `perf stat -e instructions:u -- true` succeeds on this host."""
    resolved = find_perf_binary(perf_bin)
    if not resolved:
        return False, "perf binary not found on PATH"
    probe_env = dict(os.environ)
    probe_env["LC_ALL"] = "C"
    try:
        with tempfile.TemporaryDirectory(prefix="twinlit-probe-") as tmpdir:
            csv_path = Path(tmpdir) / "probe.csv"
            proc = subprocess.run(
                [resolved, "stat", "-x", ",", "-o", str(csv_path), "-e", DEFAULT_EVENT, "--", "true"],
                capture_output=True,
                text=True,
                env=probe_env,
                timeout=15.0,
                check=False,
            )
            csv_text = csv_path.read_text(encoding="utf-8", errors="replace") if csv_path.is_file() else ""
            if proc.returncode != 0:
                detail = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip()
                return False, detail
            count = parse_perf_csv(csv_text, event=DEFAULT_EVENT)
            return True, f"{resolved}: {DEFAULT_EVENT} supported ({count})"
    except (PerfUnavailableError, OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)


def measure_command_instructions(
    cmd: Sequence[str],
    cwd: Path | None = None,
    timeout_sec: float = 120.0,
    perf_bin: str | None = None,
    env: Mapping[str, str] | None = None,
) -> CommandPmuSample:
    """Run `cmd` under `perf stat -x , -o <csv> -e instructions:u` and return parsed sample."""
    resolved = find_perf_binary(perf_bin)
    if not resolved:
        raise PerfUnavailableError("perf binary not found on PATH")
    if not cmd:
        raise ValueError("cmd must be non-empty")

    run_env = dict(os.environ)
    if env:
        run_env.update(env)
    run_env["LC_ALL"] = "C"

    with tempfile.TemporaryDirectory(prefix="twinlit-pmu-") as tmpdir:
        csv_path = Path(tmpdir) / "perf.csv"
        full_cmd = [resolved, "stat", "-x", ",", "-o", str(csv_path), "-e", DEFAULT_EVENT, "--", *cmd]
        t0 = time.perf_counter()
        try:
            proc = subprocess.run(
                full_cmd,
                cwd=str(cwd) if cwd else None,
                env=run_env,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise LeanInvocationError(f"command timed out after {timeout_sec}s: {' '.join(cmd)}") from exc
        except OSError as exc:
            raise PerfUnavailableError(f"failed to execute perf: {exc}") from exc
        elapsed = time.perf_counter() - t0
        csv_text = csv_path.read_text(encoding="utf-8", errors="replace") if csv_path.is_file() else ""

    if proc.returncode != 0:
        combined = "\n".join(part for part in (proc.stdout, proc.stderr) if part).strip()
        try:
            _ = parse_perf_csv(csv_text, event=DEFAULT_EVENT)
        except PerfUnavailableError:
            lower_msg = combined.lower()
            if any(tok in lower_msg for tok in ("perf_event_open", "not supported", "permission", "kernel.perf_event_paranoid")):
                raise PerfUnavailableError(combined or f"perf failed with exit {proc.returncode}")
            if not csv_text.strip():
                raise PerfUnavailableError(combined or f"perf exited {proc.returncode} without CSV output")
        raise LeanInvocationError(
            f"target command failed with exit {proc.returncode}: {combined or ' '.join(cmd)}"
        )

    count = parse_perf_csv(csv_text, event=DEFAULT_EVENT)
    return CommandPmuSample(
        instructions_u=count,
        wall_clock_sec=round(elapsed, 6),
        returncode=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
        command=list(cmd),
    )


def _format_imports(imports: Sequence[str]) -> str:
    cleaned = [imp.strip() for imp in imports if imp.strip()]
    if not cleaned:
        return ""
    return "\n".join(f"import {imp}" for imp in cleaned) + "\n\n"


def build_real_source(
    prelude: str,
    expr: str,
    expected: str,
    theorem_name: str = "bench_real",
    imports: Sequence[str] = (),
) -> str:
    """Build pure-ASCII Lean source proving `(<expr>) = (<expected>) := rfl`."""
    header = _format_imports(imports)
    body = prelude.rstrip()
    prefix = f"{header}{body}\n\n" if body else header
    return f"{prefix}theorem {theorem_name} : ({expr}) = ({expected}) := rfl\n"


def build_twinlit_source(
    prelude: str,
    expr: str,
    expected: str,
    theorem_name: str = "bench_twinlit",
    imports: Sequence[str] = (),
) -> str:
    """Build pure-ASCII twinlit Lean source proving `And ((<expr>) = (<expr>)) ((<expected>) = (<expected>))`."""
    header = _format_imports(imports)
    body = prelude.rstrip()
    prefix = f"{header}{body}\n\n" if body else header
    return (
        f"{prefix}theorem {theorem_name} : "
        f"And (({expr}) = ({expr})) (({expected}) = ({expected})) := And.intro rfl rfl\n"
    )


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sanitize_ident(raw: str) -> str:
    out = "".join(ch if (ch.isalnum() or ch == "_") else "_" for ch in raw)
    if not out or out[0].isdigit():
        out = "s_" + out
    return out


def _verify_lean_file(lean_cmd: Sequence[str], file_path: Path, cwd: Path | None, timeout_sec: float) -> None:
    try:
        proc = subprocess.run(
            [*lean_cmd, str(file_path)],
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise LeanInvocationError(f"Lean verification timed out for {file_path}") from exc
    except OSError as exc:
        raise LeanInvocationError(f"Failed to invoke Lean: {exc}") from exc
    if proc.returncode != 0:
        msg = "\n".join(p for p in (proc.stdout, proc.stderr) if p).strip()
        raise LeanInvocationError(f"Lean verification failed for {file_path.name}: {msg}")


def _pct_delta(candidate: float, baseline: float) -> float | None:
    if baseline == 0:
        return None
    return (candidate - baseline) / float(baseline) * 100.0


def run_twinlit_benchmark(
    baseline_prelude: str,
    slots: Sequence[SlotSpec],
    *,
    variants: Mapping[str, str] | None = None,
    reps: int = 3,
    use_lake: bool = False,
    cwd: Path | None = None,
    imports: Sequence[str] = (),
    max_aa_drift_pct: float = 1.0,
    min_gain_pct: float = 0.5,
    dry_run: bool = False,
    verify_lean: bool = True,
    timeout_sec: float = 120.0,
    measure_fn: Callable[[list[str], Path | None, float], CommandPmuSample] | None = None,
    lean_bin: str | None = None,
    lake_bin: str | None = None,
) -> dict[str, Any]:
    """Execute a rotated interleaved twinlit differential benchmark."""
    if not slots:
        raise ValueError("at least one slot is required")
    if reps < 1:
        raise ValueError("reps must be >= 1")
    seen_slots: set[str] = set()
    for spec in slots:
        slot_name = spec.slot.strip()
        if not slot_name:
            raise ValueError("slot name must be non-empty")
        if spec.slot != slot_name:
            raise ValueError(f"slot name must not have leading or trailing whitespace: {spec.slot!r}")
        if slot_name in seen_slots:
            raise ValueError(f"duplicate slot name: {slot_name}")
        seen_slots.add(slot_name)
    variant_map = dict(variants or {})
    for lbl in variant_map:
        if lbl in ("baseline", "baseline_aa"):
            raise ValueError(f"reserved arm label: {lbl}")

    need_lean_cmd = (not dry_run and measure_fn is None) or (dry_run and verify_lean)
    if use_lake:
        resolved_lake = find_lake_binary(lake_bin)
        if need_lean_cmd and not resolved_lake:
            raise LeanInvocationError("lake binary not found on PATH or ELAN_HOME")
        lean_cmd = [resolved_lake or "lake", "env", "lean"]
    else:
        resolved_lean = find_lean_binary(lean_bin)
        if need_lean_cmd and not resolved_lean:
            raise LeanInvocationError("lean binary not found on PATH or ELAN_HOME")
        lean_cmd = [resolved_lean or "lean"]

    if not dry_run and measure_fn is None:
        ok, detail = probe_perf_instructions()
        if not ok:
            raise PerfUnavailableError(detail)

    arm_sources: dict[str, str] = {"baseline": baseline_prelude, **variant_map}
    arm_order = ["baseline", "baseline_aa", *variant_map.keys()]

    with tempfile.TemporaryDirectory(prefix="twinlit-bench-") as tmpdir:
        tmp_path = Path(tmpdir)
        generated: dict[str, dict[str, dict[str, Any]]] = {}

        for arm_label, prelude in arm_sources.items():
            arm_dir = tmp_path / _sanitize_ident(arm_label)
            arm_dir.mkdir(parents=True, exist_ok=True)
            generated[arm_label] = {}
            for idx, spec in enumerate(slots):
                safe_slot = _sanitize_ident(spec.slot)
                real_src = build_real_source(
                    prelude,
                    spec.expr,
                    spec.expected,
                    theorem_name=f"twinlit_real_{idx}_{safe_slot}",
                    imports=imports,
                )
                twin_src = build_twinlit_source(
                    prelude,
                    spec.expr,
                    spec.expected,
                    theorem_name=f"twinlit_twin_{idx}_{safe_slot}",
                    imports=imports,
                )
                real_file = arm_dir / f"slot_{idx}_{safe_slot}_real.lean"
                twin_file = arm_dir / f"slot_{idx}_{safe_slot}_twin.lean"
                real_file.write_text(real_src, encoding="utf-8")
                twin_file.write_text(twin_src, encoding="utf-8")
                if dry_run and verify_lean:
                    _verify_lean_file(lean_cmd, real_file, cwd, timeout_sec)
                    _verify_lean_file(lean_cmd, twin_file, cwd, timeout_sec)
                generated[arm_label][spec.slot] = {
                    "real_path": str(real_file),
                    "twinlit_path": str(twin_file),
                    "real_sha256": sha256_text(real_src),
                    "twinlit_sha256": sha256_text(twin_src),
                }

        # Identical-source A/A negative control reuses baseline's exact pinned files.
        generated["baseline_aa"] = generated["baseline"]

        if dry_run:
            return {
                "schema": SCHEMA_VERSION,
                "status": "dry_run",
                "event": DEFAULT_EVENT,
                "dry_run": True,
                "lean_verified": verify_lean,
                "reps": reps,
                "use_lake": use_lake,
                "arm_order": arm_order,
                "slots": [
                    {
                        "slot": s.slot,
                        "group": s.group,
                        "expr": s.expr,
                        "expected": s.expected,
                    }
                    for s in slots
                ],
                "arms": {
                    arm: {
                        "control_kind": "identical-source-AA" if arm == "baseline_aa" else "primary",
                        "slots": {
                            s.slot: {
                                "real_sha256": generated[arm][s.slot]["real_sha256"],
                                "twinlit_sha256": generated[arm][s.slot]["twinlit_sha256"],
                            }
                            for s in slots
                        },
                    }
                    for arm in arm_order
                },
            }

        runner = measure_fn or (lambda cmd, c, t: measure_command_instructions(cmd, cwd=c, timeout_sec=t))
        raw_samples: dict[str, dict[str, dict[str, list[int]]]] = {
            arm: {s.slot: {"real": [], "twinlit": []} for s in slots} for arm in arm_order
        }
        execution_trace: list[dict[str, Any]] = []

        for rep in range(reps):
            for slot_idx, spec in enumerate(slots):
                shift = (rep + slot_idx) % len(arm_order)
                rotated = arm_order[shift:] + arm_order[:shift]
                for arm in rotated:
                    entry = generated[arm][spec.slot]
                    real_sample = runner([*lean_cmd, entry["real_path"]], cwd, timeout_sec)
                    twin_sample = runner([*lean_cmd, entry["twinlit_path"]], cwd, timeout_sec)
                    raw_samples[arm][spec.slot]["real"].append(real_sample.instructions_u)
                    raw_samples[arm][spec.slot]["twinlit"].append(twin_sample.instructions_u)
                    execution_trace.append(
                        {
                            "rep": rep,
                            "slot": spec.slot,
                            "arm": arm,
                            "real_instructions_u": real_sample.instructions_u,
                            "twinlit_instructions_u": twin_sample.instructions_u,
                            "delta": twinlit_delta(real_sample.instructions_u, twin_sample.instructions_u),
                        }
                    )

    arms_summary: dict[str, Any] = {}
    rep_totals: dict[str, list[int]] = {}

    for arm in arm_order:
        slot_rows: list[dict[str, Any]] = []
        tot_min_real = 0
        tot_min_twin = 0
        tot_min_net = 0
        tot_paired_min_net = 0
        tot_median_net = 0.0
        arm_rep_sums = [0 for _ in range(reps)]

        for spec in slots:
            reals = raw_samples[arm][spec.slot]["real"]
            twins = raw_samples[arm][spec.slot]["twinlit"]
            pairs = list(zip(reals, twins))
            deltas = [twinlit_delta(r, t) for r, t in pairs]
            for rep_i, d in enumerate(deltas):
                arm_rep_sums[rep_i] += d
            min_r, min_t = min_of_n_interleaved(pairs)
            med_r, med_t = median_of_n_interleaved(pairs)
            min_net = twinlit_delta(min_r, min_t)
            med_net = float(med_r) - float(med_t)
            paired_min_net = min(deltas)

            tot_min_real += min_r
            tot_min_twin += min_t
            tot_min_net += min_net
            tot_paired_min_net += paired_min_net
            tot_median_net += med_net

            slot_rows.append(
                {
                    "slot": spec.slot,
                    "group": spec.group,
                    "expr": spec.expr,
                    "expected": spec.expected,
                    "real_samples": reals,
                    "twinlit_samples": twins,
                    "deltas": deltas,
                    "min_real": min_r,
                    "min_twinlit": min_t,
                    "min_net_real_minus_twinlit": min_net,
                    "paired_min_net": paired_min_net,
                    "median_real": med_r,
                    "median_twinlit": med_t,
                    "median_net_real_minus_twinlit": med_net,
                    "real_sha256": generated[arm][spec.slot]["real_sha256"],
                    "twinlit_sha256": generated[arm][spec.slot]["twinlit_sha256"],
                }
            )

        rep_totals[arm] = arm_rep_sums
        arms_summary[arm] = {
            "control_kind": "identical-source-AA" if arm == "baseline_aa" else "primary",
            "slots": slot_rows,
            "rep_net_totals": arm_rep_sums,
            "total_min_real": tot_min_real,
            "total_min_twinlit": tot_min_twin,
            "total_min_net_real_minus_twinlit": tot_min_net,
            "total_paired_min_net": tot_paired_min_net,
            "total_median_net_real_minus_twinlit": tot_median_net,
        }

    aa_pairs = list(zip(rep_totals["baseline"], rep_totals["baseline_aa"]))
    aa_ok, aa_drift_pct = check_negative_control(aa_pairs, max_drift_pct=max_aa_drift_pct)
    min_aa_base, _ = min_of_n_interleaved(aa_pairs)
    if min_aa_base <= 0:
        aa_reason = "non_positive_baseline_net"
        aa_diagnostic: str | None = (
            f"baseline min rep net (real - twinlit) is {min_aa_base} <= 0; "
            "workload too trivial or twinlit elaboration exceeds reduction cost, "
            "so relative A/A drift check cannot pass"
        )
    elif not aa_ok:
        aa_reason = "drift_exceeded"
        aa_diagnostic = (
            f"A/A negative control drift {aa_drift_pct:.3f}% exceeds max_aa_drift_pct={max_aa_drift_pct:.3f}%"
        )
    else:
        aa_reason = "ok"
        aa_diagnostic = None

    comparisons: dict[str, Any] = {}
    base_arm = arms_summary["baseline"]
    for arm in arm_order:
        if arm == "baseline":
            continue
        cur_arm = arms_summary[arm]
        inc_pairs = list(zip(rep_totals["baseline"], rep_totals[arm]))
        promo = classify_promotion(
            inc_pairs,
            aa_pairs,
            min_gain_pct=min_gain_pct,
            max_aa_drift_pct=max_aa_drift_pct,
            min_samples=3,
        )
        comparisons[arm] = {
            "net_min_delta": cur_arm["total_min_net_real_minus_twinlit"] - base_arm["total_min_net_real_minus_twinlit"],
            "net_min_pct": _pct_delta(
                cur_arm["total_min_net_real_minus_twinlit"],
                base_arm["total_min_net_real_minus_twinlit"],
            ),
            "net_median_delta": cur_arm["total_median_net_real_minus_twinlit"] - base_arm["total_median_net_real_minus_twinlit"],
            "net_median_pct": _pct_delta(
                cur_arm["total_median_net_real_minus_twinlit"],
                base_arm["total_median_net_real_minus_twinlit"],
            ),
            "promotion": promo,
        }

    pareto_rows = [
        {
            "arm": arm,
            "total_min_net_real_minus_twinlit": arms_summary[arm]["total_min_net_real_minus_twinlit"],
            "total_median_net_real_minus_twinlit": arms_summary[arm]["total_median_net_real_minus_twinlit"],
        }
        for arm in arm_order
        if arm != "baseline_aa"
    ]
    frontier = [
        row["arm"]
        for row in pareto_workload_frontier(
            pareto_rows,
            ["total_min_net_real_minus_twinlit", "total_median_net_real_minus_twinlit"],
        )
    ]

    return {
        "schema": SCHEMA_VERSION,
        "status": "ok",
        "event": DEFAULT_EVENT,
        "dry_run": False,
        "reps": reps,
        "use_lake": use_lake,
        "arm_order": arm_order,
        "aa_negative_control": {
            "passed": aa_ok,
            "drift_pct": None if aa_drift_pct == float("inf") else aa_drift_pct,
            "max_aa_drift_pct": max_aa_drift_pct,
            "reason": aa_reason,
            "diagnostic": aa_diagnostic,
        },
        "arms": arms_summary,
        "comparisons": comparisons,
        "pareto_frontier": frontier,
        "execution_trace": execution_trace,
    }


def _parse_slot_arg(raw: str, index: int) -> SlotSpec:
    if "=" not in raw:
        raise ValueError(f"--slot must be '<expr>=<expected>' (got {raw!r})")
    lhs, expected = raw.rsplit("=", 1)
    lhs = lhs.strip()
    expected = expected.strip()
    if not lhs or not expected:
        raise ValueError(f"--slot expression and expected value must be non-empty (got {raw!r})")
    slot_name = f"slot_{index}"
    expr = lhs
    if "::" in lhs:
        maybe_name, maybe_expr = lhs.split("::", 1)
        if maybe_name.strip() and maybe_expr.strip():
            slot_name = maybe_name.strip()
            expr = maybe_expr.strip()
    return SlotSpec(slot=slot_name, expr=expr, expected=expected)


def _load_slots_json(path: Path) -> list[SlotSpec]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError(f"{path}: expected non-empty JSON array of slot objects")
    specs: list[SlotSpec] = []
    for idx, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(f"{path}[{idx}]: expected object")
        expr = str(item.get("expr", "")).strip()
        expected = str(item.get("expected", "")).strip()
        if not expr or not expected:
            raise ValueError(f"{path}[{idx}]: missing non-empty 'expr' or 'expected'")
        raw_slot = item.get("slot")
        slot = f"slot_{idx}" if raw_slot is None else str(raw_slot).strip()
        group = str(item.get("group") or "default").strip()
        specs.append(SlotSpec(slot=slot, expr=expr, expected=expected, group=group))
    return specs


def _render_text_summary(report: dict[str, Any]) -> str:
    status = report.get("status", "unknown")
    if status == "dry_run":
        return (
            f"twinlit dry-run ({report.get('schema')}): "
            f"arms={','.join(report.get('arm_order', []))} "
            f"slots={len(report.get('slots', []))} "
            f"lean_verified={report.get('lean_verified')}"
        )
    aa_info = report["aa_negative_control"]
    lines = [
        f"twinlit PMU report ({report.get('schema')}): event={report.get('event')} reps={report.get('reps')}",
        (
            f"A/A negative control: passed={aa_info['passed']} "
            f"drift_pct={aa_info['drift_pct']} reason={aa_info.get('reason', 'unknown')}"
        ),
    ]
    if aa_info.get("diagnostic"):
        lines.append(f"  diagnostic: {aa_info['diagnostic']}")
    for arm, info in report.get("arms", {}).items():
        lines.append(
            f"  arm={arm}: total_min_net={info['total_min_net_real_minus_twinlit']} "
            f"total_median_net={info['total_median_net_real_minus_twinlit']:.1f} "
            f"(min_real={info['total_min_real']}, min_twin={info['total_min_twinlit']})"
        )
    for arm, comp in report.get("comparisons", {}).items():
        promo = comp["promotion"]
        lines.append(
            f"  compare {arm} vs baseline: verdict={promo['verdict']} "
            f"net_min_delta={comp['net_min_delta']} gain_pct={promo.get('gain_pct')}"
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="twinlit_pmu.py",
        description="Differential PMU (real - twinlit instructions:u) benchmark harness for Lean 4.",
    )
    parser.add_argument("--probe", action="store_true", help="Probe perf instructions:u and Lean/Lake availability.")
    parser.add_argument("--baseline", type=Path, default=None, help="Path to baseline .lean prelude/implementation file.")
    parser.add_argument(
        "--variant",
        action="append",
        default=[],
        help="Variant arm as '<label>=<path/to/file.lean>' (repeatable).",
    )
    parser.add_argument(
        "--slot",
        action="append",
        default=[],
        help="Benchmark slot as '<expr>=<expected>' or '<name>::<expr>=<expected>' (repeatable).",
    )
    parser.add_argument("--slots-json", type=Path, default=None, help="JSON file containing slot specs.")
    parser.add_argument("--reps", type=int, default=3, help="Interleaved repetitions per slot (default: 3).")
    parser.add_argument("--use-lake", action="store_true", help="Invoke `lake env lean` instead of standalone `lean`.")
    parser.add_argument("--cwd", type=Path, default=None, help="Working directory for Lean/Lake execution.")
    parser.add_argument("--import", dest="imports", action="append", default=[], help="Lean module import (repeatable).")
    parser.add_argument("--max-aa-drift-pct", type=float, default=1.0, help="Max A/A negative control drift pct (default: 1.0).")
    parser.add_argument("--min-gain-pct", type=float, default=0.5, help="Min gain pct for PROMOTE verdict (default: 0.5).")
    parser.add_argument("--dry-run", action="store_true", help="Generate (and verify) Lean files without running perf.")
    parser.add_argument(
        "--verify-lean",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Verify generated Lean files during --dry-run (default: True).",
    )
    parser.add_argument("--timeout-sec", type=float, default=120.0, help="Per-invocation timeout in seconds.")
    parser.add_argument("--json", action="store_true", help="Emit JSON report.")
    parser.add_argument("--out", type=Path, default=None, help="Write JSON report to path.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.probe:
        perf_ok, perf_detail = probe_perf_instructions()
        lean_bin = find_lean_binary()
        lake_bin = find_lake_binary()
        payload = {
            "schema": SCHEMA_VERSION,
            "status": "ok" if perf_ok else "pmu_unavailable",
            "event": DEFAULT_EVENT,
            "perf_available": perf_ok,
            "perf_detail": perf_detail,
            "lean_available": lean_bin is not None,
            "lean_bin": lean_bin,
            "lake_available": lake_bin is not None,
            "lake_bin": lake_bin,
        }
        if args.out is not None:
            args.out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(
                f"perf_available={perf_ok} ({perf_detail}); "
                f"lean={lean_bin or 'missing'}; lake={lake_bin or 'missing'}"
            )
        return 0

    slots: list[SlotSpec] = []
    try:
        if args.slots_json is not None:
            slots.extend(_load_slots_json(args.slots_json))
        for raw_slot in args.slot:
            slots.append(_parse_slot_arg(raw_slot, len(slots)))
        if not slots:
            raise ValueError("provide at least one --slot or --slots-json")

        baseline_prelude = ""
        if args.baseline is not None:
            if not args.baseline.is_file():
                raise ValueError(f"baseline file not found: {args.baseline}")
            baseline_prelude = args.baseline.read_text(encoding="utf-8")

        variants: dict[str, str] = {}
        for raw_var in args.variant:
            if "=" not in raw_var:
                raise ValueError(f"--variant must be '<label>=<file.lean>' (got {raw_var!r})")
            label, vpath_str = raw_var.split("=", 1)
            label = label.strip()
            vpath = Path(vpath_str.strip())
            if not label or not vpath.is_file():
                raise ValueError(f"invalid variant {raw_var!r}: file not found")
            variants[label] = vpath.read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        err_payload = {"schema": SCHEMA_VERSION, "status": "error", "error": str(exc)}
        if args.out is not None:
            args.out.write_text(json.dumps(err_payload, indent=2) + "\n", encoding="utf-8")
        if args.json:
            print(json.dumps(err_payload, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2

    try:
        report = run_twinlit_benchmark(
            baseline_prelude,
            slots,
            variants=variants,
            reps=args.reps,
            use_lake=args.use_lake,
            cwd=args.cwd,
            imports=args.imports,
            max_aa_drift_pct=args.max_aa_drift_pct,
            min_gain_pct=args.min_gain_pct,
            dry_run=args.dry_run,
            verify_lean=args.verify_lean,
            timeout_sec=args.timeout_sec,
        )
    except PerfUnavailableError as exc:
        err_payload = {"schema": SCHEMA_VERSION, "status": "pmu_unavailable", "error": str(exc)}
        if args.out is not None:
            args.out.write_text(json.dumps(err_payload, indent=2) + "\n", encoding="utf-8")
        if args.json:
            print(json.dumps(err_payload, indent=2))
        else:
            print(f"pmu_unavailable: {exc}", file=sys.stderr)
        return 3
    except (LeanInvocationError, ValueError) as exc:
        err_payload = {"schema": SCHEMA_VERSION, "status": "error", "error": str(exc)}
        if args.out is not None:
            args.out.write_text(json.dumps(err_payload, indent=2) + "\n", encoding="utf-8")
        if args.json:
            print(json.dumps(err_payload, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.out is not None:
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(_render_text_summary(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
