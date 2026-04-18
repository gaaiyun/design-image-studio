"""Tests for scripts/session.py - session manager."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = PROJECT_ROOT / "scripts" / "session.py"


def run_session(tmp_path: Path, *args: str) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(SCRIPT), "--base-dir", str(tmp_path), *args]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False)


def test_init_creates_manifest_and_changelog(tmp_path: Path) -> None:
    result = run_session(tmp_path, "init", "test-session",
                         "--brief", "my brief", "--task", "poster", "--aspect", "3:4")
    assert result.returncode == 0, result.stderr
    s_dir = tmp_path / "test-session"
    assert s_dir.exists()
    assert (s_dir / "manifest.json").exists()
    assert (s_dir / "CHANGELOG.md").exists()

    manifest = json.loads((s_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "test-session"
    assert manifest["brief"] == "my brief"
    assert manifest["task"] == "poster"
    assert manifest["iterations"] == []
    assert manifest["final_version"] is None


def test_init_rejects_duplicate(tmp_path: Path) -> None:
    run_session(tmp_path, "init", "dup", "--brief", "x")
    second = run_session(tmp_path, "init", "dup", "--brief", "y")
    assert second.returncode != 0
    assert "already exists" in second.stderr


def test_add_appends_iteration(tmp_path: Path) -> None:
    run_session(tmp_path, "init", "s1", "--brief", "x")
    result = run_session(tmp_path, "add", "s1", "--version", "v1",
                         "--note", "first try", "--score", "6.5")
    assert result.returncode == 0
    manifest = json.loads((tmp_path / "s1" / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["iterations"]) == 1
    assert manifest["iterations"][0]["version"] == "v1"
    assert manifest["iterations"][0]["score"] == 6.5
    cl = (tmp_path / "s1" / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "v1" in cl
    assert "6.5" in cl


def test_promote_marks_final(tmp_path: Path) -> None:
    run_session(tmp_path, "init", "s1", "--brief", "x")
    run_session(tmp_path, "add", "s1", "--version", "v1", "--note", "first")
    run_session(tmp_path, "add", "s1", "--version", "v2", "--note", "improved")
    result = run_session(tmp_path, "promote", "s1", "--version", "v2")
    assert result.returncode == 0
    manifest = json.loads((tmp_path / "s1" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["final_version"] == "v2"
    assert "promoted_at" in manifest


def test_promote_rejects_unknown_version(tmp_path: Path) -> None:
    run_session(tmp_path, "init", "s1", "--brief", "x")
    run_session(tmp_path, "add", "s1", "--version", "v1", "--note", "first")
    result = run_session(tmp_path, "promote", "s1", "--version", "v99")
    assert result.returncode != 0
    assert "not found" in result.stderr


def test_list_shows_session(tmp_path: Path) -> None:
    run_session(tmp_path, "init", "alpha", "--brief", "first one", "--task", "poster")
    run_session(tmp_path, "init", "beta", "--brief", "second one", "--task", "ppt")
    result = run_session(tmp_path, "list")
    assert result.returncode == 0
    assert "alpha" in result.stdout
    assert "beta" in result.stdout
    assert "poster" in result.stdout
    assert "ppt" in result.stdout


def test_show_includes_changelog(tmp_path: Path) -> None:
    run_session(tmp_path, "init", "s1", "--brief", "demo", "--task", "poster")
    run_session(tmp_path, "add", "s1", "--version", "v1", "--note", "unique-note-marker")
    result = run_session(tmp_path, "show", "s1")
    assert result.returncode == 0
    assert "CHANGELOG.md" in result.stdout
    assert "unique-note-marker" in result.stdout
