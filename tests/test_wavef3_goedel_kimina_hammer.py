"""Unit tests for Wave F.3 Goedel-Architect, Kimina, and LeanHammer integrations."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "lean" / "blueprint_dag_scheduler.py"
PROTOCOL = ROOT / "references" / "protocols" / "goedel-kimina-hammer-pipeline.md"

_SPEC = importlib.util.spec_from_file_location("blueprint_dag_scheduler", SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules["blueprint_dag_scheduler"] = _MOD
_SPEC.loader.exec_module(_MOD)

DIAMOND = """import Mathlib.Data.Nat.Basic

set_option autoImplicit false

def base_val (n : Nat) : Nat := n + 1

lemma left_branch (n : Nat) : base_val n > 0 := by
  sorry_using [base_val]

lemma right_branch (n : Nat) : base_val n >= 1 := by
  sorry_using [base_val]

theorem sink_goal (n : Nat) : base_val n >= 1 := by
  sorry_using [left_branch, right_branch]
"""


def test_goedel_architect_dag_waves_and_slice():
    dag = _MOD.parse_blueprint_dag(DIAMOND)
    assert dag["is_acyclic"] is True
    assert dag["sinks"] == ["sink_goal"]
    assert dag["waves"] == [["base_val"], ["left_branch", "right_branch"], ["sink_goal"]]
    assert dag["unproved_nodes"] == ["left_branch", "right_branch", "sink_goal"]

    sliced = _MOD.slice_isolated_context(DIAMOND, dag, "left_branch")
    assert "def base_val" in sliced
    assert "lemma left_branch" in sliced
    assert "lemma right_branch" not in sliced
    assert "theorem sink_goal" not in sliced


def test_goedel_architect_cycle_detection():
    cyclic = "lemma a : True := by sorry_using [b]\nlemma b : True := by sorry_using [a]\n"
    dag = _MOD.parse_blueprint_dag(cyclic)
    assert dag["is_acyclic"] is False
    assert sorted(dag["cycles"][0]) == ["a", "b"]


def test_kimina_header_batch_grouping():
    hdr_a = "import Mathlib.Data.Nat.Basic\nset_option autoImplicit false"
    hdr_b = "import Mathlib.Data.Int.Basic\nset_option autoImplicit false"
    groups = _MOD.group_batch_by_header(
        [
            {"custom_id": "1", "code": f"{hdr_a}\ntheorem t1 : True := trivial"},
            {"custom_id": "2", "code": f"{hdr_a}\n-- comment\ntheorem t2 : True := trivial"},
            {"custom_id": "3", "code": f"{hdr_b}\ntheorem t3 : True := trivial"},
        ]
    )
    assert len(groups) == 2
    sizes = sorted(len(v) for v in groups.values())
    assert sizes == [1, 2]


def test_leanhammer_cascade_and_fail_closed_core():
    core = _MOD.build_hammer_cascade(
        goal_type="alpha x + beta y <= gamma z",
        local_hyps=["h_other : p = q", "h_alpha : alpha x <= 5", "h_bg : beta y + 5 <= gamma z"],
        imports=["Init"],
    )
    assert core["hammer_available"] is False
    assert core["ranked_local_premises"] == ["h_bg", "h_alpha"]
    assert all(step["engine"] != "LeanHammer" for step in core["steps"])

    with_hammer = _MOD.build_hammer_cascade(
        goal_type="IsContinuous f",
        local_hyps=["hf : IsContinuous f"],
        imports=["Hammer", "Mathlib.Topology.Basic"],
    )
    assert with_hammer["hammer_available"] is True
    assert any(step["tactic"] == "hammer [hf]" for step in with_hammer["steps"])


def test_protocol_doc_exists_and_inv001_clean():
    assert PROTOCOL.is_file()
    text = PROTOCOL.read_text(encoding="utf-8")
    assert "arXiv:2606.06468" in text
    assert "arXiv:2504.21230" in text
    assert "arXiv:2506.07477" in text
    # INV-001 typographic-free check
    for forbidden in ("\u2018", "\u2019", "\u201c", "\u201d", "\u2013", "\u2014", "\u200b", "\ufeff"):
        assert forbidden not in text
