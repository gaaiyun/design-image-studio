"""Tests for scripts/cli.py - subcommand dispatch."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLI = PROJECT_ROOT / "scripts" / "cli.py"


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(CLI), *args],
                          capture_output=True, text=True, encoding="utf-8", check=False)


def test_help_prints_banner() -> None:
    for variant in ([], ["-h"], ["--help"], ["help"]):
        result = run_cli(*variant)
        assert result.returncode == 0
        assert "design-image-studio" in result.stdout
        assert "plan" in result.stdout
        assert "verify" in result.stdout


def test_unknown_subcommand_returns_error() -> None:
    result = run_cli("nonexistent-cmd-xyz")
    assert result.returncode == 2
    assert "Unknown subcommand" in result.stderr


def test_alias_resolves_to_full_command() -> None:
    """`g` should dispatch to gen → design_image.py and call its --help."""
    result = run_cli("g", "--help")
    assert result.returncode == 0
    assert "--brief" in result.stdout


def test_brainstorm_prints_template() -> None:
    result = run_cli("brainstorm")
    assert result.returncode == 0
    assert "Brainstorming" in result.stdout or "brainstorming" in result.stdout
    assert "BRAINSTORM.md" in result.stdout


def test_session_subcommand_dispatches() -> None:
    result = run_cli("session", "--help")
    assert result.returncode == 0
    assert "init" in result.stdout
    assert "list" in result.stdout
