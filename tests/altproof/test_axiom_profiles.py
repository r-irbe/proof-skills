from importlib import import_module


def test_profile_requires_evidence_for_named_declaration(tmp_path, capsys):
    profile = import_module("altproof.axiom_profiles")
    listing = tmp_path / "axioms.txt"
    listing.write_text("error: unknown constant Target\n")
    assert profile.main([str(listing)]) != 0
    assert "No axiom results" in capsys.readouterr().err

    listing.write_text("'Other' does not depend on any axioms\n")
    assert profile.main([str(listing), "--require-declaration", "Target"]) != 0
    assert "Target" in capsys.readouterr().err


def test_profile_rejects_conflicting_results_for_same_name(tmp_path, capsys):
    profile = import_module("altproof.axiom_profiles")
    listing = tmp_path / "axioms.txt"
    listing.write_text(
        "'Target' depends on axioms: [Candidate.oracle]\n"
        "'Target' does not depend on any axioms\n"
    )
    assert profile.main([str(listing)]) != 0
    assert "Conflicting axiom results for Target" in capsys.readouterr().err


def test_profile_accepts_complete_listing_with_equivalent_duplicates(tmp_path):
    profile = import_module("altproof.axiom_profiles")
    listing = tmp_path / "axioms.txt"
    listing.write_text(
        "'Target' depends on axioms: [propext,\n Quot.sound]\n"
        "'Target' depends on axioms: [Quot.sound, propext]\n"
        "'Other' does not depend on any axioms\n"
    )
    assert profile.main([
        str(listing), "--require-declaration", "Target", "--require-declaration", "Other",
    ]) == 0
