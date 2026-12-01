"""Unit tests for `scripts/skill-audit/check_conformance.py`."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "skill-audit"))

import check_conformance  # noqa: E402


def _make_skill(
    skills_dir: Path,
    name: str,
    description: str,
    body: str,
) -> Path:
    skill_dir = skills_dir / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    content = (
        "---\n"
        f'name: "{name}"\n'
        "description: |\n"
        + "\n".join(f"  {line}" for line in description.splitlines())
        + "\n"
        "tier: warm\n"
        "handoffs:\n"
        "  predecessors: []\n"
        "  successors: []\n"
        "---\n\n"
        + body
    )
    path = skill_dir / "SKILL.md"
    path.write_text(content, encoding="utf-8")
    return path


def _valid_desc(extra: str = "kernel proofs") -> str:
    return (
        f"USE FOR: {extra}.\n"
        "DO NOT USE FOR: unrelated tasks.\n"
        "TRIGGERS: test, skill."
    )


def _valid_body(extra: str = "") -> str:
    return (
        "## Workflow\n"
        "1. Run check.\n\n"
        f"{extra}\n"
        "## Recovery\n"
        "- Stop on error.\n\n"
        "## Handoffs\n"
        "- Done.\n"
    )


def test_inline_skill_refs_ignore_lean_at_identifiers_and_fenced_blocks(tmp_path: Path):
    skills_dir = tmp_path / "skills"
    _make_skill(skills_dir, "lean-proof", _valid_desc(), _valid_body())
    target_path = _make_skill(
        skills_dir,
        "lean-sample",
        _valid_desc(),
        _valid_body(
            "Use `@Nat.rec`, @Int.ofNat, and `@lean-proof` here.\n"
            "```lean\n"
            "-- inside fence @lean-nonexistent should be ignored\n"
            "def f := @Nat.rec\n"
            "```\n"
            "Line after fence checks `@lean-nonexistent` and bare @lean-nonexistent.\n"
        ),
    )

    skills = check_conformance.load_skills(skills_dir)
    res = check_conformance.audit_inline_skill_refs(skills, tmp_path)

    assert res["valid_refs"] == 1
    assert res["redirect_refs"] == []
    unresolved = res["unresolved_refs"]
    assert len(unresolved) == 2
    assert all(r["target"] == "@lean-nonexistent" for r in unresolved)

    expected_line = (
        target_path.read_text(encoding="utf-8")
        .splitlines()
        .index("Line after fence checks `@lean-nonexistent` and bare @lean-nonexistent.")
        + 1
    )
    assert all(r["line"] == expected_line for r in unresolved)


def test_inline_skill_refs_line_start_inline_backticks_and_dotted_identifiers(tmp_path: Path):
    skills_dir = tmp_path / "skills"
    _make_skill(skills_dir, "lean-proof", _valid_desc(), _valid_body())
    target_path = _make_skill(
        skills_dir,
        "lean-sample",
        _valid_desc(),
        _valid_body(
            "```inline-code``` then @lean-nonexistent\n"
            "Lowercase dotted identifiers @nat.add, @foo.bar, and @lean-proof.bar are ignored.\n"
            "Sentence-final @lean-nonexistent. is still flagged.\n"
        ),
    )

    skills = check_conformance.load_skills(skills_dir)
    res = check_conformance.audit_inline_skill_refs(skills, tmp_path)

    assert res["valid_refs"] == 0
    assert res["redirect_refs"] == []
    unresolved = res["unresolved_refs"]
    assert [(r["line"], r["target"]) for r in unresolved] == [
        (
            target_path.read_text(encoding="utf-8")
            .splitlines()
            .index("```inline-code``` then @lean-nonexistent")
            + 1,
            "@lean-nonexistent",
        ),
        (
            target_path.read_text(encoding="utf-8")
            .splitlines()
            .index("Sentence-final @lean-nonexistent. is still flagged.")
            + 1,
            "@lean-nonexistent",
        ),
    ]


def test_audit_v2_description_budget_threshold(tmp_path: Path):
    skills_dir = tmp_path / "skills"
    exact_320_pad = "x" * (
        320
        - len("USE FOR: .\nDO NOT USE FOR: unrelated.\nTRIGGERS: alpha.")
    )
    desc_320 = f"USE FOR: {exact_320_pad}.\nDO NOT USE FOR: unrelated.\nTRIGGERS: alpha."
    assert len(desc_320.strip()) == 320

    desc_321 = f"USE FOR: {exact_320_pad}y.\nDO NOT USE FOR: unrelated.\nTRIGGERS: alpha."
    assert len(desc_321.strip()) == 321

    _make_skill(skills_dir, "lean-ok", desc_320, _valid_body())
    _make_skill(skills_dir, "lean-over", desc_321, _valid_body())

    skills = check_conformance.load_skills(skills_dir)
    res = check_conformance.audit_v2(skills)

    assert res["non_v2"] == []
    assert res["over_budget_descriptions"] == [{"skill": "lean-over", "chars": 321}]
