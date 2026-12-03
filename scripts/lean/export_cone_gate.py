#!/usr/bin/env python3
"""Pre-submission Lean 4 export cone, axiom closure, and vacuity gate.

Combines static lexical/fidelity/vacuity analysis (`lean_source_lex`,
`axiom_audit`, `proof_quality`) with kernel-level `collectExportCone` and
`collectActiveRuntimeCone` inspection via `export_cone_probe.lean`.

Scoped Unicode policy (INV-001; pure ASCII).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import axiom_audit  # noqa: E402
import lean_source_lex  # noqa: E402
import proof_quality  # noqa: E402

SCHEMA_VERSION = "proof-skills.export-cone-gate.v1"
PROBE_LEAN = HERE / "export_cone_probe.lean"

STANDARD_AXIOMS = frozenset({"propext", "Classical.choice", "Quot.sound"})
FORBIDDEN_AXIOMS = frozenset(
    {
        "sorryAx",
        "Lean.ofReduceBool",
        "Lean.ofReduceNat",
        "Lean.trustCompiler",
    }
)

BANNED_TOKEN_RULES: list[tuple[str, re.Pattern[str], str]] = [
    ("BANNED_SORRY", re.compile(r"\b(?:sorry|admit|sorryAx|mkSorry)\b"), "Incomplete proof placeholder (sorry/admit)"),
    ("BANNED_UNSAFE", re.compile(r"\b(?:unsafe|implemented_by|extern|skipKernelTC)\b"), "Unsafe kernel/compiler escape attribute or modifier"),
    ("BANNED_PARTIAL", re.compile(r"\bpartial\b"), "Partial definition bypasses totality checking"),
    ("BANNED_CMD", re.compile(r"(?:^|\s)(?:#eval|#exit|#reduce)\b"), "Debug command (#eval/#exit/#reduce) left in submission"),
]

NATIVE_DECIDE_RE = re.compile(r"\bnative_decide\b|\bdecide\s*\+\s*native\b|\bbv_decide\b")
KEEP_NATIVE_RE = re.compile(r"\bKEEP\b", re.IGNORECASE)
SIMP_ATTR_RE = re.compile(r"@\[[^\]]*\bsimp\b[^\]]*\]")
WITNESS_NAME_RE = re.compile(
    r"^\s*(?:@\[[^\]]*\]\s*)*(?:(?:private|protected|public|scoped|noncomputable)\s+)*"
    r"(?:theorem|lemma)\s+([A-Za-z_][A-Za-z0-9_.']*)",
    re.MULTILINE,
)


@dataclass
class GateFinding:
    stage: str
    code: str
    severity: str
    file: str
    line: int
    declaration: str
    message: str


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
    for cand in (
        elan_home / "toolchains" / "leanprover--lean4---v4.34.1" / "bin" / "lean",
        elan_home / "bin" / "lean",
    ):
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


def load_expected_axioms(path: Path | None) -> set[str]:
    if path is None:
        return set()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not all(isinstance(x, str) for x in data):
        raise ValueError(f"{path}: expected JSON array of axiom name strings")
    return set(data)


def _has_nearby_keep(raw_lines: list[str], line_no: int, window: int = 6) -> bool:
    lo = max(0, line_no - 1 - window)
    hi = min(len(raw_lines), line_no + window)
    for idx in range(lo, hi):
        if KEEP_NATIVE_RE.search(raw_lines[idx]):
            return True
    return False


def _has_hypothesis_binder(signature: str) -> bool:
    binders = proof_quality._extract_binders_list(signature)
    for b in binders:
        if b.get("bracket") != "(":
            continue
        b_type = str(b.get("type", "")).strip()
        if not b_type:
            continue
        if not proof_quality._is_value_type(b_type):
            return True
    return False


def _collect_witness_names(neutral_text: str) -> set[str]:
    witness_names: set[str] = set()
    for m in WITNESS_NAME_RE.finditer(neutral_text):
        full_name = m.group(1)
        short_name = full_name.rsplit(".", 1)[-1]
        if full_name.endswith("_nonvacuous") or short_name.endswith("_nonvacuous"):
            witness_names.add(full_name)
            witness_names.add(short_name)
    return witness_names


def run_static_checks_on_file(
    path: Path,
    *,
    expected_axioms: set[str],
    allow_native_decide: bool = False,
    require_witness: bool = False,
) -> list[GateFinding]:
    findings: list[GateFinding] = []
    rel_label = str(path)
    raw_text = path.read_text(encoding="utf-8")
    raw_lines = raw_text.splitlines()

    try:
        neutral = lean_source_lex.neutralize_lean_source(raw_text)
    except ValueError as exc:
        findings.append(
            GateFinding(
                stage="lexical",
                code="LEX_ERROR",
                severity="error",
                file=rel_label,
                line=1,
                declaration="<file>",
                message=str(exc),
            )
        )
        return findings

    # Stage 1: Raw source `axiom` declarations and banned tokens
    for line_no, qual_name in axiom_audit.extract_raw_axioms_from_file(path):
        if qual_name not in expected_axioms and qual_name.rsplit(".", 1)[-1] not in expected_axioms:
            findings.append(
                GateFinding(
                    stage="lexical",
                    code="CUSTOM_SOURCE_AXIOM",
                    severity="error",
                    file=rel_label,
                    line=line_no,
                    declaration=qual_name,
                    message=f"Source axiom declaration `{qual_name}` is not in expected axioms allowlist",
                )
            )

    for line_no, neut_line in enumerate(neutral.splitlines(), start=1):
        if not neut_line.strip():
            continue
        for code, pat, msg in BANNED_TOKEN_RULES:
            if pat.search(neut_line):
                findings.append(
                    GateFinding(
                        stage="lexical",
                        code=code,
                        severity="error",
                        file=rel_label,
                        line=line_no,
                        declaration="<file>",
                        message=f"{msg}: `{neut_line.strip()[:120]}`",
                    )
                )
        if not allow_native_decide and NATIVE_DECIDE_RE.search(neut_line):
            if not _has_nearby_keep(raw_lines, line_no):
                findings.append(
                    GateFinding(
                        stage="lexical",
                        code="NATIVE_DECIDE_BANNED",
                        severity="error",
                        file=rel_label,
                        line=line_no,
                        declaration="<file>",
                        message="Compiler-trusted `native_decide`/`bv_decide` without nearby KEEP justification",
                    )
                )

    # Stage 2: Fidelity, tautology, and vacuity checks via proof_quality
    fidelity = proof_quality.audit_fidelity_defects(raw_text)
    seen_fidelity: set[tuple[str, int, str]] = set()
    for defect in fidelity.get("defects", []):
        key = (defect["category"], int(defect["line"]), defect["theorem"])
        seen_fidelity.add(key)
        findings.append(
            GateFinding(
                stage="vacuity",
                code=defect["category"],
                severity="error",
                file=rel_label,
                line=int(defect["line"]),
                declaration=defect["theorem"],
                message=f"[{defect['code']}] {defect['detail']}",
            )
        )

    stripped_lines = proof_quality._strip_lean_comments(raw_lines)
    stripped_text = "\n".join(stripped_lines)
    thm_blocks = proof_quality.extract_theorem_blocks(stripped_text)

    for thm in thm_blocks:
        thm["docstring"] = proof_quality._extract_preceding_docstring(raw_lines, thm["line"])
        for cand in proof_quality.find_tautology_candidates(thm):
            ctype = cand["type"]
            if ctype in proof_quality.FIDELITY_CODE_MAP:
                continue
            if ctype in ("truth-stub", "truth-stub-term"):
                sev = "error"
            elif ctype == "rfl-reflexive-candidate":
                sev = "error"
            elif ctype == "decide-closed-candidate":
                sev = "warning" if cand["severity"] == "P2" else "info"
            else:
                sev = "warning"
            findings.append(
                GateFinding(
                    stage="vacuity",
                    code=ctype.upper().replace("-", "_"),
                    severity=sev,
                    file=rel_label,
                    line=int(cand["line"]),
                    declaration=cand["theorem"],
                    message=cand["detail"],
                )
            )
        if proof_quality.is_vacuous_candidate(thm["signature"], thm["body"]):
            if not any(
                f.declaration == thm["name"] and f.line == int(thm["line"]) and f.severity == "error"
                for f in findings
            ):
                findings.append(
                    GateFinding(
                        stage="vacuity",
                        code="VACUOUS_PROOF",
                        severity="error",
                        file=rel_label,
                        line=int(thm["line"]),
                        declaration=thm["name"],
                        message="Proof discharges impossible/vacuous hypotheses (False.elim/absurd/exfalso)",
                    )
                )

    # Stage 3: Non-vacuity witness check
    witness_names = _collect_witness_names(neutral)
    for thm in thm_blocks:
        tname = thm["name"]
        if tname.endswith("_nonvacuous") or tname.endswith("_csimp"):
            continue
        line_idx = max(0, int(thm["line"]) - 1)
        header_window = "\n".join(raw_lines[max(0, line_idx - 2) : line_idx + 1])
        if SIMP_ATTR_RE.search(header_window) and (tname.endswith("_def") or "_eq_" in tname):
            continue
        if not _has_hypothesis_binder(thm["signature"]):
            continue
        expected_witness = f"{tname}_nonvacuous"
        short_expected = f"{tname.rsplit('.', 1)[-1]}_nonvacuous"
        if expected_witness in witness_names or short_expected in witness_names:
            continue
        findings.append(
            GateFinding(
                stage="witness",
                code="WITNESS_MISSING",
                severity="error" if require_witness else "warning",
                file=rel_label,
                line=int(thm["line"]),
                declaration=tname,
                message=(
                    f"Theorem `{tname}` has constrained hypotheses without a non-vacuity "
                    f"existential witness (`{expected_witness}`)"
                ),
            )
        )

    return findings


def invoke_kernel_probe(
    *,
    source: Path | None = None,
    olean_dir: Path | None = None,
    modules: Sequence[str] = (),
    project_root: Path | None = None,
    runtime_roots: Sequence[str] = (),
    proof_roots: Sequence[str] = (),
    auto_roots: Sequence[str] = (),
    timeout_sec: float = 120.0,
    lean_bin: str | None = None,
    lake_bin: str | None = None,
) -> dict[str, Any]:
    """Invoke `export_cone_probe.lean` and parse `EXPORT_CONE_JSON:...`."""
    use_lake = False
    if project_root is not None:
        if (project_root / "lakefile.lean").is_file() or (project_root / "lakefile.toml").is_file():
            use_lake = True

    if use_lake:
        resolved_lake = find_lake_binary(lake_bin)
        if not resolved_lake:
            raise FileNotFoundError("lake binary not found on PATH or ELAN_HOME")
        cmd = [resolved_lake, "env", "lean", "--run", str(PROBE_LEAN), "--"]
    else:
        resolved_lean = find_lean_binary(lean_bin)
        if not resolved_lean:
            raise FileNotFoundError("lean binary not found on PATH or ELAN_HOME")
        cmd = [resolved_lean, "--run", str(PROBE_LEAN)]

    if source is not None:
        cmd.extend(["--source", str(source.resolve())])
    elif olean_dir is not None:
        cmd.extend(["--olean-dir", str(olean_dir.resolve())])
        for mod in modules:
            cmd.extend(["--module", mod])
    else:
        raise ValueError("either source or olean_dir must be provided")

    for r in runtime_roots:
        cmd.extend(["--runtime-root", r])
    for r in proof_roots:
        cmd.extend(["--proof-root", r])
    for r in auto_roots:
        cmd.extend(["--root", r])

    try:
        proc = subprocess.run(
            cmd,
            cwd=str(project_root.resolve()) if project_root else None,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        target_desc = str(source) if source is not None else str(olean_dir)
        raise RuntimeError(
            f"export_cone_probe.lean timed out after {timeout_sec}s on {target_desc}"
        ) from exc
    except OSError as exc:
        raise RuntimeError(f"failed to invoke Lean probe: {exc}") from exc

    payload: dict[str, Any] | None = None
    for line in proc.stdout.splitlines():
        if line.startswith("EXPORT_CONE_JSON:"):
            payload = json.loads(line[len("EXPORT_CONE_JSON:") :])
            break

    if payload is None:
        combined = "\n".join(p for p in (proc.stdout, proc.stderr) if p).strip()
        raise RuntimeError(
            f"export_cone_probe.lean failed without EXPORT_CONE_JSON (rc={proc.returncode}): {combined}"
        )
    return payload


def evaluate_kernel_report(
    probe_report: dict[str, Any],
    *,
    label: str,
    expected_axioms: set[str],
    check_dead_decls: bool = False,
    suppress_missing_roots: bool = False,
) -> list[GateFinding]:
    """Convert kernel probe JSON into structured `GateFinding`s."""
    findings: list[GateFinding] = []
    if not probe_report.get("elaborationOk", False):
        msgs = probe_report.get("messages") or ["Lean elaboration failed"]
        findings.append(
            GateFinding(
                stage="kernel",
                code="KERNEL_ELABORATION_ERROR",
                severity="error",
                file=label,
                line=1,
                declaration="<file>",
                message=" ; ".join(str(m) for m in msgs[:5]),
            )
        )
        return findings

    allowed = STANDARD_AXIOMS | expected_axioms
    csimp_entries = probe_report.get("csimpTheorems") or []
    csimp_targets: set[str] = set()
    for entry in csimp_entries:
        for cname in entry.get("constants", []):
            csimp_targets.add(str(cname))

    for ax in probe_report.get("declaredAxioms") or []:
        if ax not in expected_axioms and ax.rsplit(".", 1)[-1] not in expected_axioms:
            findings.append(
                GateFinding(
                    stage="kernel",
                    code="KERNEL_DECLARED_AXIOM",
                    severity="error",
                    file=label,
                    line=1,
                    declaration=str(ax),
                    message=f"Kernel reports declared axiom `{ax}` outside expected axioms",
                )
            )

    for root in probe_report.get("roots") or []:
        rname = str(root.get("name", "<unknown>"))
        role = str(root.get("role", "auto"))
        if not root.get("found", False):
            if not suppress_missing_roots:
                findings.append(
                    GateFinding(
                        stage="kernel",
                        code="ROOT_NOT_FOUND",
                        severity="error",
                        file=label,
                        line=1,
                        declaration=rname,
                        message=f"Requested {role} root `{rname}` not found in kernel environment",
                    )
                )
            continue

        axioms = [str(a) for a in (root.get("axioms") or [])]
        for ax in axioms:
            if ax in FORBIDDEN_AXIOMS:
                findings.append(
                    GateFinding(
                        stage="kernel",
                        code="FORBIDDEN_AXIOM",
                        severity="error",
                        file=label,
                        line=1,
                        declaration=rname,
                        message=f"Transitive export cone of `{rname}` depends on forbidden axiom `{ax}`",
                    )
                )
            elif ax not in allowed and ax.rsplit(".", 1)[-1] not in expected_axioms:
                findings.append(
                    GateFinding(
                        stage="kernel",
                        code="UNEXPECTED_AXIOM",
                        severity="error",
                        file=label,
                        line=1,
                        declaration=rname,
                        message=f"Transitive export cone of `{rname}` depends on unexpected axiom `{ax}`",
                    )
                )

        if role == "runtime":
            prop_consts = [str(p) for p in (root.get("propInRuntimeCone") or [])]
            if prop_consts:
                findings.append(
                    GateFinding(
                        stage="kernel",
                        code="PROP_IN_RUNTIME_CONE",
                        severity="error",
                        file=label,
                        line=1,
                        declaration=rname,
                        message=(
                            f"Runtime active cone of `{rname}` references Prop/theorem constants "
                            f"(KERNEL-LAW-22): {', '.join(prop_consts[:8])}"
                        ),
                    )
                )
            if "Classical.choice" in axioms and rname not in csimp_targets:
                findings.append(
                    GateFinding(
                        stage="kernel",
                        code="CLASSICAL_CHOICE_WITHOUT_CSIMP",
                        severity="error",
                        file=label,
                        line=1,
                        declaration=rname,
                        message=(
                            f"Runtime declaration `{rname}` pulls Classical.choice without a @[csimp] twin (KERNEL-LAW-07)"
                        ),
                    )
                )

        if root.get("isTrueConclusion", False):
            findings.append(
                GateFinding(
                    stage="kernel",
                    code="KERNEL_TRUE_CONCLUSION",
                    severity="error",
                    file=label,
                    line=1,
                    declaration=rname,
                    message=f"Kernel type of `{rname}` reduces to `: True`",
                )
            )

        empty_dom = [str(b) for b in (root.get("emptyDomainBinders") or [])]
        if empty_dom:
            findings.append(
                GateFinding(
                    stage="kernel",
                    code="EMPTY_DOMAIN_BINDER",
                    severity="error",
                    file=label,
                    line=1,
                    declaration=rname,
                    message=f"Declaration `{rname}` has impossible/empty domain binder(s): {', '.join(empty_dom)}",
                )
            )

        unused_binders = [str(b) for b in (root.get("unusedBinders") or [])]
        if unused_binders and root.get("kind") == "thm" and not rname.endswith("_csimp"):
            findings.append(
                GateFinding(
                    stage="kernel",
                    code="KERNEL_UNUSED_BINDER",
                    severity="error",
                    file=label,
                    line=1,
                    declaration=rname,
                    message=f"Kernel Expr confirms unused explicit binder(s) in `{rname}`: {', '.join(unused_binders)}",
                )
            )

    if check_dead_decls:
        for dead in probe_report.get("deadDecls") or []:
            findings.append(
                GateFinding(
                    stage="kernel",
                    code="DEAD_DECLARATION",
                    severity="error",
                    file=label,
                    line=1,
                    declaration=str(dead),
                    message=f"Declaration `{dead}` is unreachable from specified export-cone roots",
                )
            )

    return findings


def run_gate(
    *,
    targets: Sequence[Path] = (),
    lean_dir: Path | None = None,
    source: Path | None = None,
    olean_dir: Path | None = None,
    modules: Sequence[str] = (),
    project_root: Path | None = None,
    runtime_roots: Sequence[str] = (),
    proof_roots: Sequence[str] = (),
    auto_roots: Sequence[str] = (),
    expected_axioms: set[str] | None = None,
    allow_native_decide: bool = False,
    require_witness: bool = False,
    check_dead_decls: bool = False,
    strict: bool = False,
    no_lean: bool = False,
    require_lean: bool = False,
    timeout_sec: float = 120.0,
    probe_fn: Any = None,
) -> dict[str, Any]:
    exp_ax = set(expected_axioms or set())
    lean_files: list[Path] = []
    if source is not None:
        if not source.is_file():
            raise FileNotFoundError(f"source file not found: {source}")
        lean_files.append(source)
    if lean_dir is not None:
        if not lean_dir.exists():
            raise FileNotFoundError(f"lean-dir not found: {lean_dir}")
        lean_files.extend(axiom_audit.iter_lean_files(lean_dir))
    for t in targets:
        if t.is_file():
            lean_files.append(t)
        elif t.is_dir():
            lean_files.extend(axiom_audit.iter_lean_files(t))
        else:
            raise FileNotFoundError(f"target not found: {t}")

    # Deduplicate preserving order
    seen_paths: set[Path] = set()
    unique_files: list[Path] = []
    for p in lean_files:
        rp = p.resolve()
        if rp not in seen_paths:
            seen_paths.add(rp)
            unique_files.append(p)

    if not unique_files and olean_dir is None:
        raise ValueError("no Lean files or --olean-dir targets specified")

    all_findings: list[GateFinding] = []
    for lp in unique_files:
        all_findings.extend(
            run_static_checks_on_file(
                lp,
                expected_axioms=exp_ax,
                allow_native_decide=allow_native_decide,
                require_witness=require_witness,
            )
        )

    kernel_reports: list[dict[str, Any]] = []
    kernel_status = "disabled"
    if not no_lean:
        lean_avail = find_lean_binary() is not None
        if probe_fn is None and not lean_avail:
            if require_lean:
                raise FileNotFoundError("lean binary not found on PATH or ELAN_HOME (--require-lean)")
            kernel_status = "skipped_no_lean"
        else:
            kernel_status = "executed"
            caller = probe_fn or invoke_kernel_probe
            if olean_dir is not None:
                rep = caller(
                    olean_dir=olean_dir,
                    modules=modules,
                    project_root=project_root,
                    runtime_roots=runtime_roots,
                    proof_roots=proof_roots,
                    auto_roots=auto_roots,
                    timeout_sec=timeout_sec,
                )
                kernel_reports.append({"target": str(olean_dir), "report": rep})
                all_findings.extend(
                    evaluate_kernel_report(
                        rep,
                        label=str(olean_dir),
                        expected_axioms=exp_ax,
                        check_dead_decls=check_dead_decls,
                    )
                )
            else:
                multi_file = len(unique_files) > 1
                for lp in unique_files:
                    rep = caller(
                        source=lp,
                        project_root=project_root,
                        runtime_roots=runtime_roots,
                        proof_roots=proof_roots,
                        auto_roots=auto_roots,
                        timeout_sec=timeout_sec,
                    )
                    kernel_reports.append({"target": str(lp), "report": rep})
                    all_findings.extend(
                        evaluate_kernel_report(
                            rep,
                            label=str(lp),
                            expected_axioms=exp_ax,
                            check_dead_decls=check_dead_decls,
                            suppress_missing_roots=multi_file,
                        )
                    )
                if multi_file:
                    found_roots = {
                        (str(r.get("name", "")), str(r.get("role", "auto")))
                        for entry in kernel_reports
                        for r in (entry["report"].get("roots") or [])
                        if r.get("found", False)
                    }
                    missing_anchor = str(lean_dir or unique_files[0])
                    requested = (
                        [(r, "runtime") for r in runtime_roots]
                        + [(r, "proof") for r in proof_roots]
                        + [(r, "auto") for r in auto_roots]
                    )
                    for rname, role in requested:
                        if (rname, role) not in found_roots:
                            all_findings.append(
                                GateFinding(
                                    stage="kernel",
                                    code="ROOT_NOT_FOUND",
                                    severity="error",
                                    file=missing_anchor,
                                    line=1,
                                    declaration=rname,
                                    message=f"Requested {role} root `{rname}` not found in kernel environment",
                                )
                            )

    blocking = [
        f
        for f in all_findings
        if f.severity == "error" or (strict and f.severity == "warning")
    ]
    warnings = [f for f in all_findings if f.severity == "warning"]
    infos = [f for f in all_findings if f.severity == "info"]

    return {
        "schema": SCHEMA_VERSION,
        "passed": len(blocking) == 0,
        "strict": strict,
        "kernel_status": kernel_status,
        "files_checked": [str(p) for p in unique_files],
        "blocking_count": len(blocking),
        "warning_count": len(warnings),
        "info_count": len(infos),
        "findings": [asdict(f) for f in all_findings],
        "kernel_reports": kernel_reports,
    }


def render_markdown_report(result: dict[str, Any]) -> str:
    lines = [
        "# Export Cone & Vacuity Pre-Submission Gate Report",
        "",
        f"- **Schema**: `{result['schema']}`",
        f"- **Passed**: `{result['passed']}`",
        f"- **Kernel Status**: `{result['kernel_status']}`",
        f"- **Files Checked**: `{len(result['files_checked'])}`",
        f"- **Blocking Findings**: `{result['blocking_count']}`",
        f"- **Warnings**: `{result['warning_count']}`",
        "",
    ]
    findings = result.get("findings") or []
    if findings:
        lines.append("## Findings")
        lines.append("")
        lines.append("| Severity | Stage | Code | Location | Declaration | Message |")
        lines.append("|---|---|---|---|---|---|")
        for f in findings:
            msg = str(f["message"]).replace("|", "\\|")
            lines.append(
                f"| {f['severity']} | {f['stage']} | `{f['code']}` | "
                f"`{f['file']}:{f['line']}` | `{f['declaration']}` | {msg} |"
            )
    else:
        lines.append("Zero findings.")
    lines.append("")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="export_cone_gate.py",
        description="Pre-submission Lean 4 collectExportCone, axiom closure, and vacuity gate.",
    )
    parser.add_argument("targets", nargs="*", type=Path, help="Optional .lean files or directories.")
    parser.add_argument("--lean-dir", type=Path, default=None, help="Directory of .lean files to scan.")
    parser.add_argument("--source", type=Path, default=None, help="Single .lean source file to audit.")
    parser.add_argument("--olean-dir", type=Path, default=None, help="Compiled .olean directory to inspect.")
    parser.add_argument("--module", action="append", default=[], help="Target Lean module name for --olean-dir.")
    parser.add_argument("--project-root", type=Path, default=None, help="Lake project root (uses `lake env lean` if lakefile exists).")
    parser.add_argument("--runtime-root", action="append", default=[], help="Runtime declaration root for collectActiveRuntimeCone (repeatable).")
    parser.add_argument("--proof-root", action="append", default=[], help="Proof declaration root (repeatable).")
    parser.add_argument("--root", action="append", default=[], help="General export-cone root (repeatable).")
    parser.add_argument("--expected-axioms", type=Path, default=None, help="JSON file listing allowed project axioms.")
    parser.add_argument("--allow-native-decide", action="store_true", help="Allow native_decide/bv_decide without KEEP annotation.")
    parser.add_argument("--require-witness", action="store_true", help="Make missing non-vacuity witness a blocking error.")
    parser.add_argument("--check-dead-decls", action="store_true", help="Fail if target decls are unreachable from specified roots.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as blocking errors.")
    parser.add_argument("--no-lean", action="store_true", help="Run static/vacuity checks only without invoking Lean.")
    parser.add_argument("--require-lean", action="store_true", help="Fail with exit 2 if lean binary is missing.")
    parser.add_argument("--timeout-sec", type=float, default=120.0, help="Timeout per Lean probe invocation.")
    parser.add_argument("--json", action="store_true", help="Emit JSON report.")
    parser.add_argument("--output", type=Path, default=None, help="Write Markdown report to file.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        expected_ax = load_expected_axioms(args.expected_axioms)
        result = run_gate(
            targets=args.targets,
            lean_dir=args.lean_dir,
            source=args.source,
            olean_dir=args.olean_dir,
            modules=args.module,
            project_root=args.project_root,
            runtime_roots=args.runtime_root,
            proof_roots=args.proof_root,
            auto_roots=args.root,
            expected_axioms=expected_ax,
            allow_native_decide=args.allow_native_decide,
            require_witness=args.require_witness,
            check_dead_decls=args.check_dead_decls,
            strict=args.strict,
            no_lean=args.no_lean,
            require_lean=args.require_lean,
            timeout_sec=args.timeout_sec,
        )
    except (FileNotFoundError, ValueError) as exc:
        if args.json:
            print(json.dumps({"schema": SCHEMA_VERSION, "passed": False, "error": str(exc)}, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2
    except (RuntimeError, subprocess.SubprocessError) as exc:
        if args.json:
            print(json.dumps({"schema": SCHEMA_VERSION, "passed": False, "error": str(exc)}, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(render_markdown_report(result), encoding="utf-8")

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        status = "PASS" if result["passed"] else "FAIL"
        print(
            f"{status}: export_cone_gate checked {len(result['files_checked'])} file(s), "
            f"kernel={result['kernel_status']}, "
            f"blocking={result['blocking_count']}, warnings={result['warning_count']}"
        )
        for f in result["findings"][:30]:
            print(
                f"  [{f['severity'].upper()}] {f['file']}:{f['line']} ({f['code']} @ {f['declaration']}): {f['message']}",
                file=sys.stderr if not result["passed"] else sys.stdout,
            )

    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
