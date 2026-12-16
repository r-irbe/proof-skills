"""Unit tests for `scripts/lint/rule_citations.py`."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "lint"))

import rule_citations  # noqa: E402


def _catalog(tmp_path: Path, entries: list[dict], schema: str = "lean-rules-catalog.v1") -> Path:
    path = tmp_path / "rule-catalog.v1.json"
    path.write_text(json.dumps({"schema": schema, "engine": "lean-rules", "entries": entries}), encoding="utf-8")
    return path


def _write(tmp_path: Path, rel: str, text: str) -> str:
    path = tmp_path / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return rel


def test_resolving_citations_pass(tmp_path: Path):
    catalog = _catalog(tmp_path, [{"rule_id": "rule-lean-no-native-decide", "status": "active"}])
    files = [_write(tmp_path, "GUARDRAILS.md", "Banned (`rule-lean-no-native-decide`).\n")]
    errors, warnings, n_ids = rule_citations.check(tmp_path, files, catalog)
    assert errors == []
    assert warnings == []
    assert n_ids == 1


def test_dangling_citation_fails_with_site(tmp_path: Path):
    catalog = _catalog(tmp_path, [{"rule_id": "rule-lean-no-native-decide", "status": "active"}])
    dangling = "rule-lean-" + "no-native-decid"
    files = [_write(tmp_path, "docs/a.md", f"ok\nsee {dangling} for details\n")]
    errors, _, _ = rule_citations.check(tmp_path, files, catalog)
    assert errors == [f"dangling rule id '{dangling}' (not in rule-catalog.v1.json) cited at docs/a.md:2"]


def test_deprecated_citation_warns(tmp_path: Path):
    old_id = "rule-lean-" + "old"
    catalog = _catalog(tmp_path, [{"rule_id": old_id, "status": "deprecated"}])
    files = [_write(tmp_path, "a.md", f"{old_id}\n")]
    errors, warnings, _ = rule_citations.check(tmp_path, files, catalog)
    assert errors == []
    assert warnings == [f"deprecated rule id '{old_id}' cited at a.md:1"]


def test_family_patterns_and_embedded_tokens_are_not_ids(tmp_path: Path):
    catalog = _catalog(tmp_path, [])
    text = (
        "rule-lean-no-unbounded-{gevrey-norm,piola-drift}\n"
        "rule-lean-no-*\n"
        "xrule-lean-foo and rule-lean-bar_baz\n"
    )
    files = [_write(tmp_path, "a.md", text)]
    errors, _, n_ids = rule_citations.check(tmp_path, files, catalog)
    assert errors == []
    assert n_ids == 0


def test_missing_or_wrong_schema_catalog_fails_closed(tmp_path: Path):
    sample_id = "rule-lean-" + "x"
    files = [_write(tmp_path, "a.md", f"{sample_id}\n")]
    errors, _, _ = rule_citations.check(tmp_path, files, tmp_path / "absent.json")
    assert len(errors) == 1 and errors[0].startswith("rule catalog not found:")
    errors, _, _ = rule_citations.check(tmp_path, files, _catalog(tmp_path, [], schema="v0"))
    assert len(errors) == 1 and "must declare schema 'lean-rules-catalog.v1'" in errors[0]


def test_non_text_and_undecodable_files_are_skipped(tmp_path: Path):
    catalog = _catalog(tmp_path, [])
    ghost_bytes = b"rule-lean-" + b"ghost"
    (tmp_path / "blob.wasm").write_bytes(ghost_bytes)
    (tmp_path / "bad.md").write_bytes(b"\xff\xfe " + ghost_bytes)
    errors, _, n_ids = rule_citations.check(tmp_path, ["blob.wasm", "bad.md"], catalog)
    assert errors == []
    assert n_ids == 0


def test_tracked_files_excludes_the_engine_submodule():
    files = rule_citations.tracked_files(ROOT)
    assert files, "expected tracked files"
    assert not any(f == "tools/lean-lsp-mcp" or f.startswith("tools/lean-lsp-mcp/") for f in files)
