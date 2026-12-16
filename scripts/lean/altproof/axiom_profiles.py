#!/usr/bin/env python3
"""Axiom-profile tiers over the corpus's declaration listing.

Recreated 2026-10-16: the original tool was referenced by AXIOM_PROFILES.md
but was never committed and was lost to a working-tree clobber; this
reconstruction reads the canonical audit listing instead of probing the
build itself, so it needs no lake environment.

Classification (per named, axiom-probeable declaration):
  - constructive        : no axioms at all
  - standard-classical  : every dependency within {propext, Quot.sound,
                          Classical.choice} (Lean's standard classical trio)
  - non-standard        : anything else (the failure class; must be 0)

Usage: python3 -m altproof.axiom_profiles [listing path]
Default listing: docs/tracking/axiom_output.txt (or discovered via lean-project.toml)
Regenerate the listing first with:
  python3 scripts/lean/axiom_audit.py --generate-script \
    && lake env lean scripts/_axiom_check.lean > docs/tracking/axiom_output.txt
"""
import re
import sys

STD = {'propext', 'Quot.sound', 'Classical.choice'}


AXIOM_RESULT = re.compile(
    r"^'(?P<name>[^\n]+?)'[ \t]+"
    r"(?:depends on axioms:[ \t]*\[(?P<axioms>[^\[\]]*)\]"
    r"|does not depend on any axioms)[ \t]*$",
    re.M,
)


def parse_listing(path):
    from pathlib import Path

    out = {}
    for match in AXIOM_RESULT.finditer(Path(path).read_text(encoding="utf-8")):
        name = match["name"]
        deps = [axiom.strip() for axiom in (match["axioms"] or "").split(",") if axiom.strip()]
        if name in out and set(out[name]) != set(deps):
            raise ValueError(f"Conflicting axiom results for {name}")
        out[name] = deps
    return out


def main(argv=None):
    import argparse
    import os
    default_listing = 'docs/tracking/axiom_output.txt'
    if not os.path.exists(default_listing):
        try:
            from .project_config import load_project_config
            cfg = load_project_config()
            cand = cfg.root / cfg.raw.get('axioms', {}).get('axiom_output', 'docs/tracking/axiom_output.txt')
            default_listing = str(cand)
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="Axiom-profile tiers over a Lean corpus's declaration listing.")
    parser.add_argument("pos_listing", nargs="?", default=None, help="Optional positional path to axiom_output.txt")
    parser.add_argument("--listing", default=default_listing, help="Path to axiom_output.txt")
    parser.add_argument(
        "--require-declaration",
        action="append",
        default=[],
        help="Exact declaration that must appear in the listing (repeatable)",
    )
    parser.add_argument(
        "--allow-axioms",
        default=None,
        help="Comma-separated allowed standard axioms (defaults to propext,Quot.sound,Classical.choice)",
    )
    parser.add_argument(
        "--extra-axioms",
        default=os.environ.get("ALTPROOF_EXTRA_AXIOMS", ""),
        help="Comma-separated additional allowed custom axioms",
    )
    args = parser.parse_args(argv)
    listing = args.pos_listing if args.pos_listing is not None else args.listing
    allowed = (
        {a.strip() for a in args.allow_axioms.split(",") if a.strip()}
        if args.allow_axioms is not None
        else set(STD)
    )
    if args.extra_axioms:
        allowed |= {a.strip() for a in args.extra_axioms.split(",") if a.strip()}

    try:
        ax = parse_listing(listing)
    except (OSError, ValueError) as error:
        print(f"Axiom listing unavailable: {error}", file=sys.stderr)
        return 2
    if not ax:
        print(f"No axiom results in {listing}", file=sys.stderr)
        return 2
    missing = sorted(set(args.require_declaration) - ax.keys())
    if missing:
        print(f"Missing axiom results for: {', '.join(missing)}", file=sys.stderr)
        return 2
    tiers = {'constructive': 0, 'standard-classical': 0, 'non-standard': 0}
    bad = []
    for name, deps in ax.items():
        if not deps:
            tiers['constructive'] += 1
        elif set(deps) <= allowed:
            tiers['standard-classical'] += 1
        else:
            tiers['non-standard'] += 1
            bad.append((name, deps))
    total = sum(tiers.values())
    print(f"declarations profiled: {total}")
    for k in ('constructive', 'standard-classical', 'non-standard'):
        share = (100.0 * tiers[k] / total) if total else 0.0
        print(f"  {k}: {tiers[k]} ({share:.1f}%)")
    for name, deps in bad[:10]:
        print(f"  NON-STANDARD: {name}: {deps}")
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main())
