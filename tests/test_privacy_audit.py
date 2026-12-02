"""Unit tests for `scripts/lint/privacy_audit.py`."""

from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "lint"))

import privacy_audit  # noqa: E402


def _synthetic_leak_text() -> str:
    # Assemble tokens dynamically so this test file stays privacy-clean.
    return "/" + "home" + "/" + "radu/private-" + "lava" + "pool\n"


def _make_zip_bytes(inner_name: str, inner_body: bytes) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(inner_name, inner_body)
    return buf.getvalue()


def test_skips_top_level_and_nested_target_dirs(tmp_path: Path):
    assert "target" in privacy_audit.SKIP_DIRS

    leak = _synthetic_leak_text()
    top_target = tmp_path / "target" / "release"
    top_target.mkdir(parents=True)
    (top_target / "artifact.txt").write_text(leak, encoding="utf-8")
    (top_target / "bundle.zip").write_bytes(_make_zip_bytes("leak.txt", leak.encode("utf-8")))

    nested_target = tmp_path / "crates" / "analyzer" / "target" / "debug"
    nested_target.mkdir(parents=True)
    (nested_target / "libfoo.so").write_bytes(b"\x7fELF" + leak.encode("ascii"))

    findings, scanned = privacy_audit.audit_tree(tmp_path)
    assert findings == []
    assert scanned == 0


def test_catches_leaks_outside_target_and_in_target_named_files(tmp_path: Path):
    leak = _synthetic_leak_text()
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    (src_dir / "target.rs").write_text("// " + leak, encoding="utf-8")
    (tmp_path / "target_notes.md").write_text("clean public note\n", encoding="utf-8")

    findings, scanned = privacy_audit.audit_tree(tmp_path)
    assert scanned == 2
    assert len(findings) == 2
    assert {f.file for f in findings} == {"src/target.rs"}
    assert {f.rule for f in findings} == {"workstation-home-path", "internal-hostname-2"}


def test_catches_leaks_in_regular_file_named_target(tmp_path: Path):
    leak = _synthetic_leak_text()
    (tmp_path / "target").write_text(leak, encoding="utf-8")
    skipped_dir = tmp_path / "crates" / "foo" / "target"
    skipped_dir.mkdir(parents=True)
    (skipped_dir / "ignored.txt").write_text(leak, encoding="utf-8")

    findings, scanned = privacy_audit.audit_tree(tmp_path)
    assert scanned == 1
    assert len(findings) >= 1
    assert {f.file for f in findings} == {"target"}
    assert {f.rule for f in findings} == {"workstation-home-path", "internal-hostname-2"}

    nested_dir = tmp_path / "src"
    nested_dir.mkdir()
    (nested_dir / "target").write_text(leak, encoding="utf-8")

    findings_nested, scanned_nested = privacy_audit.audit_tree(tmp_path)
    assert scanned_nested == 2
    assert {f.file for f in findings_nested} == {"target", "src/target"}


def test_skips_submodule_git_pointer_files_while_scanning_target_files(tmp_path: Path):
    leak = _synthetic_leak_text()
    (tmp_path / ".git").write_text(
        "gitdir: ../.git/modules/" + "ea" + "sci\n", encoding="utf-8"
    )
    nested = tmp_path / "tools" / "sub"
    nested.mkdir(parents=True)
    (nested / ".git").write_text(
        "gitdir: ../../.git/modules/sub/" + leak, encoding="utf-8"
    )
    (tmp_path / "target").write_text(leak, encoding="utf-8")

    findings, scanned = privacy_audit.audit_tree(tmp_path)
    assert scanned == 1
    assert {f.file for f in findings} == {"target"}
    assert {f.rule for f in findings} == {"workstation-home-path", "internal-hostname-2"}


def test_repo_root_passes_privacy_audit():
    findings, scanned = privacy_audit.audit_tree(ROOT)
    assert findings == []
    assert scanned > 0


def test_privacy_audit_script_is_clean_when_scanned_as_exported_copy(tmp_path: Path):
    script_src = ROOT / "scripts" / "lint" / "privacy_audit.py"
    exported_script = tmp_path / "scripts" / "lint" / "privacy_audit.py"
    exported_script.parent.mkdir(parents=True)
    exported_script.write_text(script_src.read_text(encoding="utf-8"), encoding="utf-8")

    assert privacy_audit.audit_tree(tmp_path) == ([], 1)

    token_title = "Ta" + "cit"
    token_ui = token_title + "Flow"

    ui_findings = privacy_audit._scan_text(f"launch {token_ui} app\n", "sample.md")
    assert [f.rule for f in ui_findings] == ["private-ui-name"]
    assert ui_findings[0].match == token_ui

    title_findings = privacy_audit._scan_text(f"see {token_title} docs\n", "sample.md")
    assert [f.rule for f in title_findings] == ["private-project-title"]
    assert title_findings[0].match == token_title
