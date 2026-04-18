#!/usr/bin/env python3
"""
verify_image.py — 阶段 4 (verify): 自动给生成图打分

用 doubao-1.5-vision-pro 视觉模型，按 design-image-studio 的设计原则
对生成的图片做"AI 味"自查与品牌规范评估。

用法:
  # dry-run: 不调用 API，只打印检查清单
  python scripts/verify_image.py --image outputs/poster.png --dry-run

  # 实际打分（需要 ARK_API_KEY）
  python scripts/verify_image.py --image outputs/poster.png \
    --brief "为 AI 训练营生成招生海报" \
    --task poster \
    --output outputs/poster.verify.md

  # 带品牌色约束
  python scripts/verify_image.py --image outputs/poster.png \
    --brand-color "#1A6FF7" \
    --task poster

输出:
  - 控制台打印总分 + 分项分
  - 可选 --output 写一份 Markdown 报告，含修正建议
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
from datetime import datetime
from pathlib import Path

CHECKLIST = [
    {
        "key": "anti_slop",
        "weight": 2.0,
        "title": "AI 套路 (anti-slop)",
        "criteria": "Does the image avoid generic AI tropes? Specifically check for: random HUD overlays, floating UI fragments, generic gradient fog with no composition logic, cheap neon cyberpunk treatment (unless explicitly requested), noisy micro-detail, randomly scattered debris, emoji-style decorations, generic stock-photo posing.",
    },
    {
        "key": "hierarchy",
        "weight": 2.0,
        "title": "层级 (hierarchy)",
        "criteria": "Is there ONE clear hero element, with secondary elements supporting (not competing with) it? A strong hierarchy means a single focal point readable from a distance.",
    },
    {
        "key": "whitespace",
        "weight": 1.5,
        "title": "留白 (whitespace)",
        "criteria": "Is negative space treated as a deliberate design decision? For posters/PPT, is there a clean text-safe zone reserved for headline/CTA?",
    },
    {
        "key": "palette",
        "weight": 1.5,
        "title": "色彩纪律 (palette discipline)",
        "criteria": "Is the palette restricted (typically 1 dominant + 1 accent + neutrals)? Or is it a chaotic rainbow? Specifically avoid the cliché 'purple-blue gradient' unless requested.",
    },
    {
        "key": "text_legibility",
        "weight": 1.0,
        "title": "文字可读性 (text legibility)",
        "criteria": "If the image contains rendered text, is it correctly spelled and clearly readable? Chinese characters in particular often get distorted by image models — flag if any text looks malformed.",
    },
    {
        "key": "brand_alignment",
        "weight": 1.0,
        "title": "品牌契合 (brand alignment)",
        "criteria": "Does the image align with the stated brand context (if any)? Specifically check whether the brand color (if specified) actually shows up as a meaningful accent.",
    },
    {
        "key": "filler_content",
        "weight": 1.0,
        "title": "填充物 (anti-filler)",
        "criteria": "Does every element earn its place, or are there decorative objects/icons/labels added just to fill space?",
    },
]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Verify a generated image against design-image-studio quality criteria.")
    p.add_argument("--image", required=True, help="Path to the image file to verify (png/jpeg)")
    p.add_argument("--task", default="poster",
                   choices=["poster", "product", "ppt", "infographic", "teaching"])
    p.add_argument("--brief", default=None, help="Original brief, for context")
    p.add_argument("--brand-color", default=None,
                   help="Hex color the image should respect, e.g. #1A6FF7")
    p.add_argument("--vision-model", default=os.environ.get("ARK_VISION_MODEL", "doubao-1-5-vision-pro-32k-250115"))
    p.add_argument("--threshold", type=float, default=7.0,
                   help="Pass threshold (0-10). Below this triggers iterate suggestions.")
    p.add_argument("--output", default=None, help="Write verification report to this Markdown file")
    p.add_argument("--dry-run", action="store_true",
                   help="Do not call the API, just print checklist that would be sent")
    return p.parse_args()


def load_image_b64(path: Path) -> tuple[str, str]:
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path}")
    suffix = path.suffix.lower().lstrip(".")
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
            "webp": "image/webp"}.get(suffix, "image/png")
    raw = path.read_bytes()
    return base64.b64encode(raw).decode("ascii"), mime


def build_eval_prompt(args: argparse.Namespace) -> str:
    brief_block = f"User brief: {args.brief}\n" if args.brief else ""
    brand_block = f"Brand color constraint: {args.brand_color}\n" if args.brand_color else ""
    checklist_block = "\n".join(
        f"{i+1}. **{c['title']}** (weight {c['weight']}): {c['criteria']}"
        for i, c in enumerate(CHECKLIST)
    )
    return f"""You are a senior design critic evaluating a generated image against the design-image-studio quality bar.

Task type: {args.task}
{brief_block}{brand_block}
Score the image on the following 7 dimensions, each 0-10. For each dimension, be SPECIFIC about what you see (or don't see) in the image. After scoring, suggest concrete prompt-revision deltas if the score is below {args.threshold}.

CHECKLIST:
{checklist_block}

OUTPUT FORMAT (strict JSON):
```json
{{
  "scores": {{
    "anti_slop": <0-10>,
    "hierarchy": <0-10>,
    "whitespace": <0-10>,
    "palette": <0-10>,
    "text_legibility": <0-10>,
    "brand_alignment": <0-10>,
    "filler_content": <0-10>
  }},
  "comments": {{
    "anti_slop": "<concrete observation>",
    "hierarchy": "<concrete observation>",
    "whitespace": "<concrete observation>",
    "palette": "<concrete observation>",
    "text_legibility": "<concrete observation>",
    "brand_alignment": "<concrete observation>",
    "filler_content": "<concrete observation>"
  }},
  "iterate_suggestions": [
    "<actionable prompt delta, e.g. 'add `monochrome blue tone, hex 1A6FF7` to constraints'>",
    "..."
  ],
  "overall_verdict": "PASS" | "FAIL" | "BORDERLINE"
}}
```

Return ONLY the JSON, no extra prose."""


def call_doubao_vision(args: argparse.Namespace, eval_prompt: str, image_b64: str, mime: str) -> dict:
    try:
        from openai import OpenAI
    except ImportError:
        return {
            "_error": "openai SDK not installed. Run: pip install openai",
            "raw": None,
        }

    api_key = os.environ.get("ARK_API_KEY")
    if not api_key:
        return {"_error": "ARK_API_KEY not set", "raw": None}

    client = OpenAI(
        api_key=api_key,
        base_url=os.environ.get("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3"),
    )

    try:
        resp = client.chat.completions.create(
            model=args.vision_model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": eval_prompt},
                        {"type": "image_url",
                         "image_url": {"url": f"data:{mime};base64,{image_b64}"}},
                    ],
                }
            ],
        )
        text = resp.choices[0].message.content or ""
    except Exception as e:
        return {"_error": f"API call failed: {e}", "raw": None}

    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        return {"_error": f"Failed to parse JSON from model: {e}", "raw": text}


def weighted_average(scores: dict) -> float:
    total_w = 0.0
    total_s = 0.0
    for c in CHECKLIST:
        s = float(scores.get(c["key"], 0))
        total_s += s * c["weight"]
        total_w += c["weight"]
    return round(total_s / total_w, 2) if total_w else 0.0


def render_report(args: argparse.Namespace, image_path: Path, eval_prompt: str, result: dict) -> str:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines: list[str] = []
    lines.append(f"# Image Verification Report")
    lines.append("")
    lines.append(f"- **Generated at**: {ts}")
    lines.append(f"- **Image**: `{image_path}`")
    lines.append(f"- **Task**: `{args.task}`")
    if args.brief:
        lines.append(f"- **Brief**: {args.brief}")
    if args.brand_color:
        lines.append(f"- **Brand color**: `{args.brand_color}`")
    lines.append(f"- **Vision model**: `{args.vision_model}`")
    lines.append(f"- **Threshold**: {args.threshold}")
    lines.append("")

    if "_error" in result:
        lines.append(f"## Error")
        lines.append("")
        lines.append(f"> {result['_error']}")
        if result.get("raw"):
            lines.append("")
            lines.append("**Raw model output:**")
            lines.append("")
            lines.append("```")
            lines.append(str(result["raw"]))
            lines.append("```")
        return "\n".join(lines)

    scores = result.get("scores", {})
    comments = result.get("comments", {})
    suggestions = result.get("iterate_suggestions", [])
    verdict = result.get("overall_verdict", "UNKNOWN")
    weighted = weighted_average(scores)

    lines.append(f"## Summary")
    lines.append("")
    lines.append(f"- **Weighted score**: **{weighted} / 10**")
    lines.append(f"- **Verdict**: **{verdict}**")
    lines.append("")
    lines.append(f"## Scores")
    lines.append("")
    lines.append("| Dimension | Score | Weight | Comment |")
    lines.append("|---|---|---|---|")
    for c in CHECKLIST:
        s = scores.get(c["key"], "—")
        cm = comments.get(c["key"], "—")
        lines.append(f"| {c['title']} | {s} | {c['weight']} | {cm} |")
    lines.append("")

    if suggestions:
        lines.append(f"## Iterate Suggestions")
        lines.append("")
        for s in suggestions:
            lines.append(f"- {s}")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("<details>")
    lines.append("<summary>Raw evaluation prompt</summary>")
    lines.append("")
    lines.append("```text")
    lines.append(eval_prompt)
    lines.append("```")
    lines.append("")
    lines.append("</details>")

    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    image_path = Path(args.image)
    eval_prompt = build_eval_prompt(args)

    if args.dry_run:
        print("=" * 60)
        print(f"[dry-run] Would verify image: {image_path}")
        print(f"[dry-run] Vision model:        {args.vision_model}")
        print("=" * 60)
        print("\n--- Eval prompt that would be sent to vision model ---\n")
        print(eval_prompt)
        print("\n--- Checklist (7 dimensions) ---")
        for c in CHECKLIST:
            print(f"  - {c['title']:<30} weight={c['weight']}")
        print("\n[dry-run] No API call performed.")
        return 0

    if not image_path.exists():
        print(f"[error] Image not found: {image_path}", file=sys.stderr)
        return 1

    image_b64, mime = load_image_b64(image_path)
    print(f"[info] Loaded image ({len(image_b64)} chars b64, mime={mime})")
    print(f"[info] Calling vision model: {args.vision_model} ...")

    result = call_doubao_vision(args, eval_prompt, image_b64, mime)
    report_md = render_report(args, image_path, eval_prompt, result)

    print()
    print(report_md)

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(report_md, encoding="utf-8")
        print(f"\n[ok] Report written to: {out_path}")

    if "_error" in result:
        return 2
    weighted = weighted_average(result.get("scores", {}))
    return 0 if weighted >= args.threshold else 3


if __name__ == "__main__":
    sys.exit(main())
