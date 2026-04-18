"""Tests for scripts/style_extract.py - palette + geometry extraction."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = PROJECT_ROOT / "scripts" / "style_extract.py"

PIL_AVAILABLE = True
try:
    from PIL import Image
except ImportError:
    PIL_AVAILABLE = False

pytestmark = pytest.mark.skipif(not PIL_AVAILABLE, reason="Pillow not installed")


def make_solid_image(path: Path, color: tuple[int, int, int], size: tuple[int, int] = (200, 300)) -> None:
    Image.new("RGB", size, color).save(path)


def test_extract_solid_color_image(tmp_path: Path) -> None:
    img = tmp_path / "solid.png"
    make_solid_image(img, (26, 111, 247))
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--image", str(img), "--num-colors", "3"],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert result.returncode == 0
    json_start = result.stdout.find("{")
    payload = json.loads(result.stdout[json_start:result.stdout.rfind("}") + 1])
    assert "palette" in payload
    assert payload["palette"][0]["coverage_pct"] >= 99.0
    assert payload["palette"][0]["hex"] in ("#1A6FF7", "#1B6FF7", "#1A70F7")


def test_geometry_aspect_ratio(tmp_path: Path) -> None:
    img = tmp_path / "wide.png"
    make_solid_image(img, (100, 100, 100), size=(1600, 900))
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--image", str(img)],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert result.returncode == 0
    payload = json.loads(result.stdout[result.stdout.find("{"):result.stdout.rfind("}") + 1])
    assert payload["geometry"]["aspect_label"] == "16:9"


def test_dark_image_classified_as_dark(tmp_path: Path) -> None:
    img = tmp_path / "dark.png"
    make_solid_image(img, (10, 10, 12))
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--image", str(img)],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    payload = json.loads(result.stdout[result.stdout.find("{"):result.stdout.rfind("}") + 1])
    assert payload["geometry"]["luminance_label"] == "dark"


def test_output_writes_token_file(tmp_path: Path) -> None:
    img = tmp_path / "src.png"
    make_solid_image(img, (50, 60, 70))
    out_file = tmp_path / "token.json"
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--image", str(img), "--output", str(out_file)],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert result.returncode == 0
    assert out_file.exists()
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert "palette" in data
    assert "geometry" in data
