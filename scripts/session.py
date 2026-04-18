#!/usr/bin/env python3
"""
session.py — 阶段 5 (iterate) 工具化: session 管理器

把每个设计项目当作一个 session，统一管理:
  - brief 快照
  - 历次生成图 (v1.png, v2.png, ...)
  - 每次的 verify 报告
  - CHANGELOG.md 自动追加
  - manifest.json 元数据索引

子命令:
  init      创建一个新 session
  list      列出所有 session
  show      显示某个 session 的详情和历史
  add       记录一次新的迭代（自动追加到 CHANGELOG）
  promote   把某一版标为 final.png

用法:
  # 创建新 session
  python scripts/session.py init ai-training-poster \\
    --brief "AI 训练营招生主题，强调速度、增长、实战" \\
    --task poster --aspect 3:4

  # 列出所有 session
  python scripts/session.py list

  # 看详情
  python scripts/session.py show ai-training-poster

  # 记录一次迭代（在跑完 design_image.py + verify_image.py 之后）
  python scripts/session.py add ai-training-poster \\
    --version v2 \\
    --image outputs/ai-training-poster/v2.png \\
    --verify outputs/ai-training-poster/v2.verify.md \\
    --note "把背景改成米白，加严格 #1A6FF7 单色调约束"

  # 把 v3 提升为最终版
  python scripts/session.py promote ai-training-poster --version v3
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

DEFAULT_BASE = Path("outputs")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="design-image-studio session manager")
    p.add_argument("--base-dir", default=str(DEFAULT_BASE),
                   help="Where session folders live (default: outputs/)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("init", help="Create a new session folder + manifest")
    sp.add_argument("name")
    sp.add_argument("--brief", required=True)
    sp.add_argument("--task", default="poster")
    sp.add_argument("--aspect", default=None)
    sp.add_argument("--audience", default=None)
    sp.add_argument("--brand", default=None)

    sub.add_parser("list", help="List all sessions")

    sp = sub.add_parser("show", help="Show session details and history")
    sp.add_argument("name")

    sp = sub.add_parser("add", help="Record one iteration result")
    sp.add_argument("name")
    sp.add_argument("--version", required=True, help="e.g. v1, v2, v3")
    sp.add_argument("--image", default=None, help="Path to generated image")
    sp.add_argument("--verify", default=None, help="Path to verify report Markdown")
    sp.add_argument("--note", required=True, help="What changed in this iteration")
    sp.add_argument("--score", type=float, default=None,
                    help="Optional weighted score for quick comparison")

    sp = sub.add_parser("promote", help="Mark a version as final.png")
    sp.add_argument("name")
    sp.add_argument("--version", required=True)

    return p.parse_args()


def session_dir(base: Path, name: str) -> Path:
    return base / name


def manifest_path(s_dir: Path) -> Path:
    return s_dir / "manifest.json"


def changelog_path(s_dir: Path) -> Path:
    return s_dir / "CHANGELOG.md"


def cmd_init(args: argparse.Namespace) -> int:
    s_dir = session_dir(Path(args.base_dir), args.name)
    if s_dir.exists():
        print(f"[error] Session already exists: {s_dir}", file=sys.stderr)
        return 1
    s_dir.mkdir(parents=True, exist_ok=True)

    manifest = {
        "name": args.name,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "brief": args.brief,
        "task": args.task,
        "aspect": args.aspect,
        "audience": args.audience,
        "brand": args.brand,
        "iterations": [],
        "final_version": None,
    }
    manifest_path(s_dir).write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                                    encoding="utf-8")

    cl_lines = [
        f"# Session: {args.name}",
        "",
        f"- **Created**: {manifest['created_at']}",
        f"- **Task**: `{args.task}`",
        f"- **Brief**: {args.brief}",
    ]
    if args.aspect: cl_lines.append(f"- **Aspect**: `{args.aspect}`")
    if args.audience: cl_lines.append(f"- **Audience**: {args.audience}")
    if args.brand: cl_lines.append(f"- **Brand**: {args.brand}")
    cl_lines += ["", "## History", "", "_(no iterations yet)_", ""]
    changelog_path(s_dir).write_text("\n".join(cl_lines), encoding="utf-8")

    print(f"[ok] Session created: {s_dir}")
    print(f"     manifest:  {manifest_path(s_dir)}")
    print(f"     changelog: {changelog_path(s_dir)}")
    print()
    print(f"Next: generate v1 with design_image.py and then:")
    print(f"  python scripts/session.py add {args.name} --version v1 \\")
    print(f"    --image {s_dir}/v1.png --note 'first attempt'")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    base = Path(args.base_dir)
    if not base.exists():
        print(f"(no sessions: {base} does not exist)")
        return 0
    sessions = []
    for sub in base.iterdir():
        m = manifest_path(sub)
        if m.exists():
            try:
                meta = json.loads(m.read_text(encoding="utf-8"))
                sessions.append((sub.name, meta))
            except json.JSONDecodeError:
                pass
    if not sessions:
        print(f"(no valid sessions under {base})")
        return 0
    print(f"{'NAME':<35} {'TASK':<12} {'ITERS':<6} FINAL  BRIEF")
    print("-" * 100)
    for name, meta in sorted(sessions, key=lambda kv: kv[1].get("created_at", "")):
        iters = len(meta.get("iterations", []))
        final = meta.get("final_version") or "—"
        brief = (meta.get("brief", "") or "").replace("\n", " ")
        if len(brief) > 50: brief = brief[:49] + "…"
        print(f"{name:<35} {meta.get('task', '?'):<12} {iters:<6} {final:<6} {brief}")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    s_dir = session_dir(Path(args.base_dir), args.name)
    m = manifest_path(s_dir)
    if not m.exists():
        print(f"[error] Session not found: {s_dir}", file=sys.stderr)
        return 1
    meta = json.loads(m.read_text(encoding="utf-8"))
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    print()
    cl = changelog_path(s_dir)
    if cl.exists():
        print("=" * 60)
        print("CHANGELOG.md")
        print("=" * 60)
        print(cl.read_text(encoding="utf-8"))
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    s_dir = session_dir(Path(args.base_dir), args.name)
    m_path = manifest_path(s_dir)
    if not m_path.exists():
        print(f"[error] Session not found: {s_dir}. Run `init` first.", file=sys.stderr)
        return 1
    meta = json.loads(m_path.read_text(encoding="utf-8"))

    iter_record = {
        "version": args.version,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "note": args.note,
        "image": args.image,
        "verify": args.verify,
        "score": args.score,
    }
    meta.setdefault("iterations", []).append(iter_record)
    m_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    cl_path = changelog_path(s_dir)
    cl = cl_path.read_text(encoding="utf-8") if cl_path.exists() else ""
    cl = cl.replace("_(no iterations yet)_\n", "")

    new_lines = [
        f"### {args.version} ({iter_record['timestamp']})",
        "",
        f"- **Note**: {args.note}",
    ]
    if args.image: new_lines.append(f"- **Image**: `{args.image}`")
    if args.verify: new_lines.append(f"- **Verify report**: `{args.verify}`")
    if args.score is not None: new_lines.append(f"- **Score**: **{args.score} / 10**")
    new_lines.append("")

    cl_path.write_text(cl + "\n" + "\n".join(new_lines), encoding="utf-8")

    print(f"[ok] Iteration recorded: {args.version}")
    print(f"     manifest:  {m_path}")
    print(f"     changelog: {cl_path}")
    return 0


def cmd_promote(args: argparse.Namespace) -> int:
    s_dir = session_dir(Path(args.base_dir), args.name)
    m_path = manifest_path(s_dir)
    if not m_path.exists():
        print(f"[error] Session not found: {s_dir}", file=sys.stderr)
        return 1
    meta = json.loads(m_path.read_text(encoding="utf-8"))

    target = next((it for it in meta.get("iterations", []) if it["version"] == args.version), None)
    if not target:
        print(f"[error] Version {args.version} not found in iterations", file=sys.stderr)
        return 1

    src_image = target.get("image")
    if src_image:
        src = Path(src_image)
        if src.exists():
            dst = s_dir / "final.png"
            shutil.copy2(src, dst)
            print(f"[ok] Copied {src} -> {dst}")
        else:
            print(f"[warn] Image not found at {src}; only updating manifest", file=sys.stderr)

    meta["final_version"] = args.version
    meta["promoted_at"] = datetime.now().isoformat(timespec="seconds")
    m_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    cl_path = changelog_path(s_dir)
    if cl_path.exists():
        cl = cl_path.read_text(encoding="utf-8")
        promote_line = f"\n### **PROMOTED**: {args.version} ({meta['promoted_at']})\n\n> Marked as final. See `final.png`.\n"
        cl_path.write_text(cl + promote_line, encoding="utf-8")

    print(f"[ok] {args.version} promoted as final for session `{args.name}`.")
    return 0


def main() -> int:
    args = parse_args()
    handlers = {"init": cmd_init, "list": cmd_list, "show": cmd_show,
                "add": cmd_add, "promote": cmd_promote}
    return handlers[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
