#!/usr/bin/env python3
"""
multi_direction.py — 阶段 2 (plan): 一键探索三方向

围绕同一个 brief，用 design_image.py 依次跑 conservative / balanced / bold
三个方向，并生成一份 Markdown 对比报告，方便用户在视觉前先做方向选择。

用法:
  # dry-run（不调用 API，只产出 prompt 对比）
  python scripts/multi_direction.py --task poster --brief "..." --aspect 3:4

  # 真实生图（需要 ARK_API_KEY），三张图都生成
  python scripts/multi_direction.py --task poster --brief "..." --aspect 3:4 --generate

  # 只跑两个方向
  python scripts/multi_direction.py --task ppt --brief "..." --directions balanced bold

输出:
  - <output_dir>/multi-direction-<timestamp>/
    ├── compare.md              # 对比报告
    ├── conservative.json       # 三层产物
    ├── balanced.json
    ├── bold.json
    └── (--generate 时) conservative.png / balanced.png / bold.png
"""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from datetime import datetime
from pathlib import Path

DEFAULT_DIRECTIONS = ["conservative", "balanced", "bold"]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Run design_image.py against the same brief with multiple direction biases and produce a comparison report.",
    )
    p.add_argument("--task", required=True,
                   choices=["auto", "poster", "product", "ppt", "infographic", "teaching"])
    p.add_argument("--brief", required=True, help="User brief / request")
    p.add_argument("--directions", nargs="+", default=DEFAULT_DIRECTIONS,
                   choices=DEFAULT_DIRECTIONS,
                   help="Which directions to run (default: all three)")
    p.add_argument("--aspect", default=None)
    p.add_argument("--quality", default="draft",
                   choices=["draft", "final", "premium"],
                   help="Default: draft (cheap, for direction exploration)")
    p.add_argument("--audience", default=None)
    p.add_argument("--usage", default=None)
    p.add_argument("--brand", default=None)
    p.add_argument("--constraints", default=None)
    p.add_argument("--avoid", default=None)
    p.add_argument("--output-dir", default="outputs",
                   help="Parent dir for the multi-direction session folder (default: outputs)")
    p.add_argument("--generate", action="store_true",
                   help="Actually call the image API for each direction (otherwise prompt-only)")
    return p.parse_args()


def run_one_direction(args: argparse.Namespace, direction: str, session_dir: Path) -> dict:
    """Invoke design_image.py for one direction and capture its three-layer output."""
    skill_root = Path(__file__).resolve().parent
    design_script = skill_root / "design_image.py"

    cmd = [
        sys.executable, str(design_script),
        "--task", args.task,
        "--brief", args.brief,
        "--direction", direction,
        "--quality", args.quality,
    ]
    if args.aspect:
        cmd += ["--aspect", args.aspect]
    if args.audience:
        cmd += ["--audience", args.audience]
    if args.usage:
        cmd += ["--usage", args.usage]
    if args.brand:
        cmd += ["--brand", args.brand]
    if args.constraints:
        cmd += ["--constraints", args.constraints]
    if args.avoid:
        cmd += ["--avoid", args.avoid]

    if args.generate:
        out_file = session_dir / f"{direction}.png"
        cmd += ["--output", str(out_file)]
    else:
        cmd += ["--prompt-only"]

    print(f"\n>>> [{direction}] {' '.join(shlex.quote(c) for c in cmd)}")
    sys.stdout.flush()

    proc = subprocess.run(cmd, check=False, capture_output=True, text=True, encoding="utf-8")
    print(proc.stdout)
    if proc.returncode != 0:
        print(proc.stderr, file=sys.stderr)
    return parse_design_output(proc.stdout, direction, proc.returncode)


def parse_design_output(stdout: str, direction: str, exit_code: int) -> dict:
    """Extract [design_reasoning] / [compiled_brief] / [prompt] / [settings] blocks."""
    sections = {"direction": direction, "exit_code": exit_code}
    current = None
    buffer: list[str] = []

    def flush(name: str | None, lines: list[str]) -> None:
        if name is None:
            return
        text = "\n".join(lines).strip()
        if name in {"design_reasoning", "compiled_brief"}:
            try:
                sections[name] = json.loads(text)
            except json.JSONDecodeError:
                sections[name] = text
        else:
            sections[name] = text

    for line in stdout.splitlines():
        stripped = line.strip()
        if stripped == "[design_reasoning]":
            flush(current, buffer); current, buffer = "design_reasoning", []
        elif stripped == "[compiled_brief]":
            flush(current, buffer); current, buffer = "compiled_brief", []
        elif stripped == "[prompt]":
            flush(current, buffer); current, buffer = "prompt", []
        elif stripped == "[settings]":
            flush(current, buffer); current, buffer = "settings", []
        elif stripped == "[command]":
            flush(current, buffer); current, buffer = None, []
        elif current is not None:
            buffer.append(line)
    flush(current, buffer)
    return sections


def build_compare_report(args: argparse.Namespace, results: list[dict], session_dir: Path) -> str:
    lines: list[str] = []
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines.append(f"# Multi-Direction Comparison Report")
    lines.append("")
    lines.append(f"- **Generated at**: {ts}")
    lines.append(f"- **Task**: `{args.task}`")
    lines.append(f"- **Brief**: {args.brief}")
    lines.append(f"- **Quality**: `{args.quality}`")
    lines.append(f"- **Aspect**: `{args.aspect or '<task default>'}`")
    lines.append(f"- **Mode**: {'GENERATE (image saved)' if args.generate else 'PROMPT-ONLY (dry run)'}")
    lines.append(f"- **Directions**: {', '.join(r['direction'] for r in results)}")
    lines.append("")

    lines.append("## Side-by-side comparison")
    lines.append("")
    lines.append("| Direction | Mood | Composition | Palette | Detail Density |")
    lines.append("|---|---|---|---|---|")
    for r in results:
        cb = r.get("compiled_brief", {})
        if not isinstance(cb, dict):
            cb = {}
        lines.append("| {dir} | {mood} | {comp} | {pal} | {dens} |".format(
            dir=f"**{r['direction']}**",
            mood=truncate(cb.get("mood", "—"), 60),
            comp=truncate(cb.get("composition", "—"), 60),
            pal=truncate(cb.get("palette", "—"), 60),
            dens=truncate(cb.get("detail_density", "—"), 60),
        ))
    lines.append("")

    for r in results:
        d = r["direction"]
        lines.append(f"## {d.title()}")
        lines.append("")
        if r.get("exit_code") != 0:
            lines.append(f"> Exit code: {r['exit_code']} (see stderr)")
            lines.append("")
        if args.generate:
            img = session_dir / f"{d}.png"
            if img.exists():
                lines.append(f"![{d}]({img.name})")
                lines.append("")

        cb = r.get("compiled_brief", {})
        if isinstance(cb, dict):
            lines.append("**Compiled Brief (key fields):**")
            lines.append("")
            for k in ("mood", "composition", "palette", "lighting",
                      "hierarchy", "safe_zone", "detail_density"):
                v = cb.get(k)
                if v:
                    lines.append(f"- **{k}**: {v}")
            lines.append("")

        prompt = r.get("prompt", "")
        if prompt:
            lines.append("**Final Prompt:**")
            lines.append("")
            lines.append("```text")
            lines.append(prompt)
            lines.append("```")
            lines.append("")

        s = r.get("settings", "")
        if s:
            lines.append("**Settings:**")
            lines.append("")
            lines.append("```")
            lines.append(s)
            lines.append("```")
            lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Decision Helper")
    lines.append("")
    lines.append("Pick the direction by asking yourself:")
    lines.append("")
    lines.append("- **conservative** — restrained, corporate, safer; pick when audience is professional/cautious or brand is mature")
    lines.append("- **balanced** — premium editorial; safe default for most poster/PPT/product cases")
    lines.append("- **bold** — high-contrast, dramatic; pick for campaign launches, attention grabbing, when you want to break through")
    lines.append("")
    lines.append("Once decided:")
    lines.append("")
    lines.append("```powershell")
    lines.append(f"python scripts\\design_image.py `")
    lines.append(f"  --task {args.task} `")
    lines.append(f"  --brief \"{args.brief}\" `")
    lines.append(f"  --direction <chosen> `")
    lines.append(f"  --quality final `")
    lines.append(f"  --output final.png")
    lines.append("```")
    lines.append("")

    return "\n".join(lines)


def truncate(text: str, n: int) -> str:
    if not isinstance(text, str):
        text = str(text)
    text = text.replace("\n", " ").strip()
    return text if len(text) <= n else text[: n - 1] + "…"


def main() -> int:
    args = parse_args()
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    session_dir = Path(args.output_dir) / f"multi-direction-{stamp}"
    session_dir.mkdir(parents=True, exist_ok=True)

    results: list[dict] = []
    for d in args.directions:
        result = run_one_direction(args, d, session_dir)
        results.append(result)
        json_path = session_dir / f"{d}.json"
        json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    report = build_compare_report(args, results, session_dir)
    report_path = session_dir / "compare.md"
    report_path.write_text(report, encoding="utf-8")

    print("\n" + "=" * 60)
    print(f"Session dir : {session_dir}")
    print(f"Report      : {report_path}")
    for r in results:
        print(f"  - {r['direction']:<13} exit={r.get('exit_code')}")
    print("=" * 60)

    return 0 if all(r.get("exit_code") == 0 for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
