"""Verification that compiled handbook tables in vendor/itp-ontology/handbook-tables.v1.json are up-to-date."""

import compile_handbook_tables

def test_handbook_tables_in_sync():
    assert compile_handbook_tables.main(["--check"]) == 0


def test_ascii_clean_preserves_council_seats_and_votes():
    cleaned = compile_handbook_tables._ascii_clean(
        "Seat `\u03a3` replay before `\u2705`/`\U0001f7e1` (or `\U0001f7e0`/`\U0001f534`/`\u274c`) votes; "
        "council `\u03a3, \u03a6, \u039d, \u03a4, \u03a9`"
    )
    assert "Seat `Sigma`" in cleaned
    assert "`PASS`/`WARN`" in cleaned
    assert "`CHANGES`/`BLOCK`/`FAIL`" in cleaned
    assert "`Sigma, Phi, Nu, Tau, Omega`" in cleaned
