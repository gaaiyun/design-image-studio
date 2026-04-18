#!/usr/bin/env python3
"""
cli.py — design-image-studio 统一子命令入口

把 4 个核心脚本整合成一个 git 风格的 CLI:

  design-studio plan       --task poster --brief "..."         (= multi_direction.py)
  design-studio gen        --task poster --brief "..."         (= design_image.py)
  design-studio verify     --image v1.png --task poster        (= verify_image.py)
  design-studio extract    --image ref.png                     (= style_extract.py)
  design-studio session    init|list|show|add|promote          (= session.py)
  design-studio brainstorm                                     (打开 BRAINSTORM.md)

每个子命令都是对原脚本的薄包装，保留所有原参数。

也可以直接调原脚本，CLI 只是为了 UX 统一。
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent

SUBCOMMANDS = {
    "plan":       SCRIPT_DIR / "multi_direction.py",
    "gen":        SCRIPT_DIR / "design_image.py",
    "verify":     SCRIPT_DIR / "verify_image.py",
    "extract":    SCRIPT_DIR / "style_extract.py",
    "session":    SCRIPT_DIR / "session.py",
}

ALIASES = {
    "p": "plan",
    "g": "gen", "generate": "gen",
    "v": "verify",
    "e": "extract",
    "s": "session",
    "b": "brainstorm",
}


def print_banner() -> None:
    print("design-image-studio — unified CLI")
    print("=" * 60)
    print("Subcommands:")
    print("  brainstorm                Open BRAINSTORM.md (no script)")
    print("  plan        ALIAS p       Run multi_direction.py")
    print("  gen         ALIAS g       Run design_image.py (single image)")
    print("  verify      ALIAS v       Run verify_image.py (score image)")
    print("  extract     ALIAS e       Run style_extract.py (palette/composition)")
    print("  session     ALIAS s       Manage iteration sessions")
    print()
    print("Examples:")
    print("  design-studio brainstorm")
    print("  design-studio plan    --task poster --brief '...' --aspect 3:4")
    print("  design-studio gen     --task poster --brief '...' --quality final --output v1.png")
    print("  design-studio verify  --image v1.png --task poster --threshold 7.0")
    print("  design-studio extract --image ref.png --as-cli-args")
    print("  design-studio session init my-poster --brief '...' --task poster")
    print()
    print("Run `design-studio <cmd> --help` for sub-script options.")
    print("=" * 60)


def open_brainstorm() -> int:
    target = PROJECT_ROOT / "BRAINSTORM.md"
    if not target.exists():
        print(f"[error] BRAINSTORM.md not found: {target}", file=sys.stderr)
        return 1
    print(f"[info] BRAINSTORM.md location:")
    print(f"  {target}")
    print()
    print(target.read_text(encoding="utf-8"))
    return 0


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help"):
        print_banner()
        return 0

    cmd = sys.argv[1]
    cmd = ALIASES.get(cmd, cmd)

    if cmd == "brainstorm":
        return open_brainstorm()

    if cmd not in SUBCOMMANDS:
        print(f"[error] Unknown subcommand: {cmd}", file=sys.stderr)
        print()
        print_banner()
        return 2

    target_script = SUBCOMMANDS[cmd]
    if not target_script.exists():
        print(f"[error] Sub-script not found: {target_script}", file=sys.stderr)
        return 2

    fwd = sys.argv[2:]
    forwarded = [sys.executable, str(target_script), *fwd]

    proc = subprocess.run(forwarded, check=False)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
