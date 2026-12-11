"""Exercise the receiver check against real disposable Git trees."""

from hashlib import sha256
import runpy
import sys
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
check_engine_pin = runpy.run_path(str(ROOT / "scripts" / "check-engine-pin"))["check_engine_pin"]


def git(root, *args):
    result = subprocess.run(
        ["git", "-C", str(root), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.org",
         *args], capture_output=True, text=True, check=True,
    )
    return result.stdout.strip()


def pin_link(root, pin):
    git(root, "update-index", "--add", "--cacheinfo", f"160000,{pin},tools/lean-lsp-mcp")
    git(root, "commit", "--no-gpg-sign", "-qm", "Record engine gitlink")


@pytest.fixture
def checkouts(tmp_path):
    toolkit = tmp_path / "toolkit"
    engine = toolkit / "tools" / "lean-lsp-mcp"
    (engine / "bin").mkdir(parents=True)
    (engine / "src").mkdir()
    (engine / "bin" / "lean-lsp-mcp.js").write_text("export {};\n")
    (engine / "src" / "index.ts").write_text("export const version = 1;\n")
    git(engine, "init", "-q")
    git(engine, "add", "bin", "src")
    git(engine, "commit", "--no-gpg-sign", "-qm", "Record engine sources")
    pin = git(engine, "rev-parse", "HEAD")
    text_pin = toolkit / "tools" / "lean-lsp-mcp.pin"
    text_pin.write_text(pin + "\n")
    git(toolkit, "init", "-q")
    git(toolkit, "add", "tools/lean-lsp-mcp.pin")
    pin_link(toolkit, pin)
    return toolkit, engine


def write_dist(engine):
    dist = engine / "dist" / "index.js"
    dist.parent.mkdir()
    dist.write_text("export const version = 1;\n")
    return dist


def test_source_only_check_allows_unbuilt_engine(checkouts):
    toolkit, _ = checkouts
    assert check_engine_pin(toolkit) == []
    assert any("built entry point" in err for err in check_engine_pin(toolkit, require_built=True))


def test_receiver_accepts_pinned_built_engine_and_linked_launcher(checkouts, tmp_path):
    toolkit, engine = checkouts
    write_dist(engine)
    launcher = tmp_path / "configured-engine.js"
    launcher.symlink_to(engine / "bin" / "lean-lsp-mcp.js")
    assert check_engine_pin(toolkit, require_built=True, launcher=launcher) == []


def test_receiver_checks_committed_gitlink_even_if_worktree_and_text_match(checkouts):
    toolkit, engine = checkouts
    write_dist(engine)
    pin_link(toolkit, "1" * 40)
    assert check_engine_pin(toolkit) == []
    assert check_engine_pin(toolkit, require_built=True) == [
        "committed tools/lean-lsp-mcp gitlink does not match the engine pin",
    ]


@pytest.mark.parametrize("staged", [False, True])
def test_receiver_refuses_tracked_engine_drift(checkouts, staged):
    toolkit, engine = checkouts
    write_dist(engine)
    (engine / "src" / "index.ts").write_text("export const version = 2;\n")
    if staged:
        git(engine, "add", "src/index.ts")
    assert check_engine_pin(toolkit, require_built=True) == ["engine checkout has tracked changes"]


def test_receiver_checks_effective_launcher_path(checkouts, tmp_path):
    toolkit, engine = checkouts
    write_dist(engine)
    launcher = tmp_path / "different-engine.js"
    launcher.write_text("export {};\n")
    assert any("configured launcher" in err for err in
               check_engine_pin(toolkit, require_built=True, launcher=launcher))


def test_receiver_refuses_empty_or_redirected_dist(checkouts, tmp_path):
    toolkit, engine = checkouts
    dist = write_dist(engine)
    dist.write_text("")
    assert any("built entry point" in err for err in check_engine_pin(toolkit, require_built=True))
    outside = tmp_path / "outside.js"
    outside.write_text("export {};\n")
    dist.unlink()
    dist.symlink_to(outside)
    assert any("built entry point" in err for err in check_engine_pin(toolkit, require_built=True))


def test_receiver_compares_independently_approved_dist_bytes(checkouts):
    toolkit, engine = checkouts
    dist = write_dist(engine)
    approved = sha256(dist.read_bytes()).hexdigest()

    def check():
        return check_engine_pin(toolkit, require_built=True, expected_dist_sha256=approved)

    assert check() == []
    dist.write_text("export const version = 2;\n")
    assert check_engine_pin(toolkit, require_built=True) == []
    assert any("SHA-256 differs" in error for error in check())


def test_receiver_dist_digest_requires_built_mode_and_valid_syntax(checkouts):
    toolkit, _ = checkouts
    assert check_engine_pin(toolkit, expected_dist_sha256="a" * 64) == [
        "--expected-dist-sha256 requires --require-built",
    ]
    assert check_engine_pin(toolkit, require_built=True, expected_dist_sha256="A" * 64) == [
        "expected built entry point SHA-256 must be 64 lowercase hexadecimal digits",
    ]
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check-engine-pin"), "--expected-dist-sha256", "a" * 64],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 2
    assert "--expected-dist-sha256 requires --require-built" in result.stderr
