"""Tests for scripts/design_image.py - the design compiler."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = PROJECT_ROOT / "scripts" / "design_image.py"


def run_script(*args: str) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(SCRIPT), *args]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False)


@pytest.mark.parametrize("task,expected_aspect", [
    ("poster", "3:4"),
    ("product", "1:1"),
    ("ppt", "16:9"),
    ("infographic", "4:3"),
    ("teaching", "16:9"),
])
def test_default_aspect_matches_task(task: str, expected_aspect: str) -> None:
    """Each task type should default to a sensible aspect ratio."""
    result = run_script("--task", task, "--brief", "test brief", "--prompt-only")
    assert result.returncode == 0, f"stderr: {result.stderr}"
    assert f"aspect={expected_aspect}" in result.stdout


@pytest.mark.parametrize("direction", ["conservative", "balanced", "bold"])
def test_directions_produce_distinct_compiled_brief(direction: str) -> None:
    """Each direction should produce a meaningfully different mood/composition string."""
    result = run_script("--task", "poster", "--brief", "test", "--direction", direction, "--prompt-only")
    assert result.returncode == 0
    brief_block = _extract_block(result.stdout, "compiled_brief")
    assert brief_block is not None
    cb = json.loads(brief_block)
    assert cb["direction"] == direction


def test_quality_routes_to_correct_model() -> None:
    """final quality should pick Seedream 5.0 lite, draft picks 4.0."""
    result_final = run_script("--task", "poster", "--brief", "x", "--quality", "final", "--prompt-only")
    result_draft = run_script("--task", "poster", "--brief", "x", "--quality", "draft", "--prompt-only")
    assert "model=doubao-seedream-5-0-lite-260128" in result_final.stdout
    assert "model=doubao-seedream-4-0-250828" in result_draft.stdout


def test_prompt_contains_brief_text() -> None:
    """The final prompt should include the user's brief."""
    brief = "very-distinctive-brief-marker-12345"
    result = run_script("--task", "poster", "--brief", brief, "--prompt-only")
    assert result.returncode == 0
    prompt_block = _extract_block(result.stdout, "prompt")
    assert prompt_block is not None
    assert brief in prompt_block


def test_avoid_field_propagates_to_prompt() -> None:
    avoid_marker = "no-purple-blue-gradient-please"
    result = run_script("--task", "poster", "--brief", "x", "--avoid", avoid_marker, "--prompt-only")
    prompt_block = _extract_block(result.stdout, "prompt")
    assert prompt_block is not None
    assert avoid_marker in prompt_block


def _extract_block(stdout: str, name: str) -> str | None:
    """Extract a `[name]` block until the next `[`-prefixed marker line."""
    lines = stdout.splitlines()
    capturing = False
    buf: list[str] = []
    for line in lines:
        s = line.strip()
        if s == f"[{name}]":
            capturing = True
            continue
        if capturing:
            if s.startswith("[") and s.endswith("]"):
                break
            buf.append(line)
    return "\n".join(buf).strip() if buf else None
