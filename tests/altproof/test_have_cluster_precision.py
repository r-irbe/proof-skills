"""Unit tests for have_cluster structural golf detection precision (F2)."""

from __future__ import annotations

import sys
from pathlib import Path

ALTPROOF_DIR = Path(__file__).resolve().parents[2] / "scripts" / "lean" / "altproof"
if str(ALTPROOF_DIR) not in sys.path:
    sys.path.insert(0, str(ALTPROOF_DIR))

from have_cluster import detect_structural_golf_opportunities  # noqa: E402


def _patterns(proof: str) -> list[str]:
    return [f["pattern"] for f in detect_structural_golf_opportunities(proof)]


def test_unused_local_binding_respects_implicit_context_consumers_and_comments() -> None:
    proof_omega = """
have h_bound : a < b := ha
omega
"""
    assert "UNUSED_LOCAL_BINDING" not in _patterns(proof_omega)

    proof_simp_star = """
have h_eq : x = y := hxy
simp [*]
"""
    assert "UNUSED_LOCAL_BINDING" not in _patterns(proof_simp_star)

    proof_norm_num_star = """
have h_num : (2 : Nat) + 2 = 4 := rfl
norm_num [*]
"""
    assert "UNUSED_LOCAL_BINDING" not in _patterns(proof_norm_num_star)

    # `omega` inside a comment must NOT suppress UNUSED_LOCAL_BINDING.
    proof_comment_omega = """
have h_unused : a < b := ha
-- omega would close this
exact rfl
"""
    assert "UNUSED_LOCAL_BINDING" in _patterns(proof_comment_omega)

    # `omega` inside the binding's OWN body must NOT suppress UNUSED_LOCAL_BINDING.
    proof_own_body_omega = """
have h_self : a < b := by
  omega
exact rfl
"""
    assert "UNUSED_LOCAL_BINDING" in _patterns(proof_own_body_omega)

    # `let` bindings are not implicitly consumed by `omega` unless referenced.
    proof_unused_let = """
let k : Nat := 3
omega
"""
    assert "UNUSED_LOCAL_BINDING" in _patterns(proof_unused_let)

    # Tautological `x = x := by rfl` contributes nothing to `omega` and remains unused.
    proof_taut_have = """
have h_taut : x = x := by rfl
omega
"""
    assert "UNUSED_LOCAL_BINDING" in _patterns(proof_taut_have)

    # Multiline tautological `have h : x = x := by\n  rfl` must also be caught.
    proof_taut_have_multiline = """
have h_taut_ml : x = x := by
  rfl
omega
"""
    assert "UNUSED_LOCAL_BINDING" in _patterns(proof_taut_have_multiline)


def test_anonymous_have_handling_and_guillemet_lookup() -> None:
    proof_anon_guillemet = """
have : a = b := hxy
exact \u2039a = b\u203a
"""
    assert "UNUSED_LOCAL_BINDING" not in _patterns(proof_anon_guillemet)

    proof_anon_this = """
have := hxy
exact this
"""
    assert "UNUSED_LOCAL_BINDING" not in _patterns(proof_anon_this)

    proof_anon_unused = """
have : a = b := hxy
exact rfl
"""
    findings = detect_structural_golf_opportunities(proof_anon_unused)
    unused = [f for f in findings if f["pattern"] == "UNUSED_LOCAL_BINDING"]
    assert len(unused) == 1
    assert unused[0]["name"] == "this"


def test_multiline_over_decomposed_omega_chain() -> None:
    proof = """
have h1 : x < y := by
  omega
have h2 : y < z := by
  omega
omega
"""
    findings = detect_structural_golf_opportunities(proof)
    chains = [f for f in findings if f["pattern"] == "OVER_DECOMPOSED_OMEGA_CHAIN"]
    assert len(chains) == 1
    assert chains[0]["name"] == "h1"


def test_circular_have_detour_scoped_across_bullets_and_cases() -> None:
    proof_bullets = """
\u00b7 have h1 : n > 0 := ha
  exact h1
\u00b7 have h2 : n > 0 := hb
  exact h2
"""
    assert "CIRCULAR_HAVE_DETOUR" not in _patterns(proof_bullets)

    proof_cases = """
have h0 : z > 0 := hz
case left =>
  have h1 : n > 0 := ha
  exact Nat.add_pos_left h1 z
case right =>
  have h2 : n > 0 := hb
  have h3 : z > 0 := hz2
  exact Nat.add_pos_left h2 z
"""
    findings = detect_structural_golf_opportunities(proof_cases)
    circular = [f for f in findings if f["pattern"] == "CIRCULAR_HAVE_DETOUR"]
    assert len(circular) == 1
    assert circular[0]["name"] == "h3"


def test_branch_scoping_for_pipe_arrow_arms_and_non_branch_pipes() -> None:
    proof_pipe_arms = """
cases p with
| inl =>
  have h : a = b := h1
  exact h
| inr =>
  have h : a = b := h2
  exact h
"""
    assert detect_structural_golf_opportunities(proof_pipe_arms) == []

    # Sibling unused binding in first `| arm =>` must not be masked by later arm.
    proof_pipe_unused = """
cases p with
| inl =>
  have h_unused : a = b := h1
  exact rfl
| inr =>
  exact h_unused
"""
    findings = detect_structural_golf_opportunities(proof_pipe_unused)
    unused = [f for f in findings if f["pattern"] == "UNUSED_LOCAL_BINDING"]
    assert len(unused) == 1
    assert unused[0]["name"] == "h_unused"

    # Non-branch `|` expression (e.g. `|a - b|`) without `=>` must not split scopes.
    proof_abs_pipe = """
cases p with
| inl =>
  |a - b|
  have h1 : a = b := h1_proof
  |c - d|
  have h2 : a = b := h2_proof
  exact h2
"""
    assert "CIRCULAR_HAVE_DETOUR" in _patterns(proof_abs_pipe)


def test_multiline_projection_destructure_isolates_branches() -> None:
    disjoint_pipe_branches = """
cases h with
  | inl hp =>
    have a := pair.1
    exact f a hp
  | inr hq =>
    have b := pair.2
    exact g b hq
"""
    assert "MULTILINE_PROJECTION_DESTRUCTURE" not in _patterns(disjoint_pipe_branches)

    disjoint_bullets = """
· have a := pair.1
  exact f a
· have b := pair.2
  exact g b
"""
    assert "MULTILINE_PROJECTION_DESTRUCTURE" not in _patterns(disjoint_bullets)

    same_branch_projections = """
cases h with
  | inl hp =>
    have a := pair.1
    have b := pair.2
    exact f a b hp
"""
    findings = detect_structural_golf_opportunities(same_branch_projections)
    projs = [f for f in findings if f["pattern"] == "MULTILINE_PROJECTION_DESTRUCTURE"]
    assert len(projs) == 1
    assert projs[0]["name"] == "pair"


def test_circular_have_detour_ignores_let_bindings_but_catches_have_duplicates() -> None:
    let_bindings = """
let left : Projection := mkProj "a"
let right : Projection := mkProj "b"
exact ok left right
"""
    assert "CIRCULAR_HAVE_DETOUR" not in _patterns(let_bindings)

    mixed_let_and_have = """
let seed : Nat := 1
have h : Nat := seed
exact h
"""
    assert "CIRCULAR_HAVE_DETOUR" not in _patterns(mixed_let_and_have)

    dup_haves = """
have h1 : Projection := p1
have h2 : Projection := p2
exact ok h1 h2
"""
    findings = detect_structural_golf_opportunities(dup_haves)
    circ = [f for f in findings if f["pattern"] == "CIRCULAR_HAVE_DETOUR"]
    assert len(circ) == 1
    assert circ[0]["name"] == "h2"

