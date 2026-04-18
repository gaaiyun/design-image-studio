#!/usr/bin/env python3
"""
style_extract.py — 阶段 3 增强: 风格继承

输入一张参考图，自动提取:
  - 色板 (palette): 主色 / 强调色 / 中性色
  - 构图骨架 (composition_skeleton): 视觉重心、留白分布
  - 光线类型 (lighting): 自然光/棚拍/逆光/etc.
  - 整体气质 (mood)
  - 不可复制的版权特征 (avoid copy)

输出 style_token.json，可直接喂给 design_image.py 的 --constraints 字段，
也可以多次调用积累成一份 brand-style 描述库。

两种模式:
  - 算法模式 (默认): 用 Pillow 提取主色、平均亮度、长宽比；零 API 成本
  - 视觉模型模式 (--use-vision): 调用 doubao-vision，给出更细致的语义化描述

用法:
  # 算法模式（不需要 API Key）
  python scripts/style_extract.py --image refs/cool-poster.jpg

  # 视觉模型模式
  python scripts/style_extract.py --image refs/cool-poster.jpg --use-vision

  # 输出到 token 文件
  python scripts/style_extract.py --image refs/cool-poster.jpg --output style_token.json

  # 直接生成可用于 design_image.py 的命令片段
  python scripts/style_extract.py --image refs/cool-poster.jpg --as-cli-args
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
from collections import Counter
from pathlib import Path


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Extract design style tokens from a reference image.")
    p.add_argument("--image", required=True, help="Path to reference image (png/jpg/webp)")
    p.add_argument("--num-colors", type=int, default=5,
                   help="How many dominant colors to extract (algorithm mode, default 5)")
    p.add_argument("--use-vision", action="store_true",
                   help="Also call doubao-vision for semantic style description (needs ARK_API_KEY)")
    p.add_argument("--vision-model", default=os.environ.get("ARK_VISION_MODEL", "doubao-1-5-vision-pro-32k-250115"))
    p.add_argument("--output", default=None, help="Write style_token.json to this path")
    p.add_argument("--as-cli-args", action="store_true",
                   help="Print a ready-to-use --constraints/--avoid snippet for design_image.py")
    return p.parse_args()


def extract_colors_pillow(image_path: Path, num_colors: int) -> list[dict]:
    """Use Pillow's quantize + getcolors to find dominant palette."""
    try:
        from PIL import Image
    except ImportError:
        return [{"_error": "Pillow not installed. Run: pip install pillow"}]

    img = Image.open(image_path).convert("RGB")
    img.thumbnail((400, 400))
    quant = img.quantize(colors=num_colors, method=2)
    palette = quant.getpalette()
    color_counts = Counter(quant.getdata())

    total = sum(color_counts.values())
    out = []
    for idx, count in color_counts.most_common(num_colors):
        r = palette[idx * 3]
        g = palette[idx * 3 + 1]
        b = palette[idx * 3 + 2]
        hex_code = "#{:02X}{:02X}{:02X}".format(r, g, b)
        ratio = round(count / total * 100, 1)
        role = classify_color_role(r, g, b, ratio)
        out.append({
            "hex": hex_code,
            "rgb": [r, g, b],
            "coverage_pct": ratio,
            "role_guess": role,
        })
    return out


def classify_color_role(r: int, g: int, b: int, coverage_pct: float) -> str:
    """Guess whether a color is dominant/accent/neutral based on saturation + coverage."""
    max_c, min_c = max(r, g, b), min(r, g, b)
    saturation = (max_c - min_c) / max_c if max_c else 0
    luminance = 0.299 * r + 0.587 * g + 0.114 * b

    if coverage_pct >= 35 and saturation < 0.15:
        return "background_neutral"
    if coverage_pct >= 35:
        return "dominant"
    if saturation > 0.4 and coverage_pct < 20:
        return "accent"
    if luminance < 30 or luminance > 230:
        return "neutral"
    return "supporting"


def compute_image_geometry(image_path: Path) -> dict:
    """Width/height/aspect + average luminance + edge density (rough complexity proxy)."""
    try:
        from PIL import Image, ImageStat, ImageFilter
    except ImportError:
        return {"_error": "Pillow not installed"}

    img = Image.open(image_path).convert("RGB")
    w, h = img.size
    aspect = round(w / h, 3) if h else 0

    stat = ImageStat.Stat(img)
    avg_lum = round(sum(stat.mean) / 3, 1)

    edges = img.filter(ImageFilter.FIND_EDGES).convert("L")
    edge_stat = ImageStat.Stat(edges)
    edge_intensity = round(edge_stat.mean[0], 1)

    aspect_label = describe_aspect(w, h)
    luminance_label = ("dark" if avg_lum < 80
                       else "bright" if avg_lum > 175
                       else "midtone")
    complexity_label = ("low_complexity" if edge_intensity < 12
                        else "high_complexity" if edge_intensity > 28
                        else "medium_complexity")

    return {
        "width": w, "height": h, "aspect_ratio": aspect, "aspect_label": aspect_label,
        "average_luminance": avg_lum, "luminance_label": luminance_label,
        "edge_intensity": edge_intensity, "complexity_label": complexity_label,
    }


def describe_aspect(w: int, h: int) -> str:
    if h == 0:
        return "unknown"
    ratio = w / h
    candidates = {
        "1:1": 1.0, "3:4": 0.75, "4:3": 1.333, "16:9": 1.778,
        "9:16": 0.5625, "3:2": 1.5, "2:3": 0.667, "4:5": 0.8,
    }
    best = min(candidates.items(), key=lambda kv: abs(kv[1] - ratio))
    return best[0]


def call_vision_for_style(args: argparse.Namespace, image_path: Path) -> dict:
    try:
        from openai import OpenAI
    except ImportError:
        return {"_error": "openai SDK not installed. Run: pip install openai"}
    api_key = os.environ.get("ARK_API_KEY")
    if not api_key:
        return {"_error": "ARK_API_KEY not set"}

    suffix = image_path.suffix.lower().lstrip(".")
    mime = {"png": "image/png", "jpg": "image/jpeg",
            "jpeg": "image/jpeg", "webp": "image/webp"}.get(suffix, "image/png")
    b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")

    prompt = """Analyze the visual style of this reference image. Be specific and concrete.

Return STRICT JSON only, no extra prose:
```json
{
  "mood_keywords": ["3-5 keywords describing emotional/aesthetic mood"],
  "lighting_type": "e.g. natural_daylight | studio | golden_hour | high_contrast | flat_diffuse",
  "composition_skeleton": "e.g. centered_subject | rule_of_thirds | diagonal | asymmetric_left | grid",
  "subject_focus": "what the visual hero is",
  "style_lineage": ["e.g. editorial_magazine, japanese_minimal, brutalist_poster, art_deco"],
  "do_inherit": "concrete things future generations should keep",
  "do_not_inherit": "concrete things that are copyright-sensitive or too unique to copy"
}
```"""

    client = OpenAI(api_key=api_key,
                    base_url=os.environ.get("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3"))
    try:
        resp = client.chat.completions.create(
            model=args.vision_model,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                ],
            }],
        )
        text = (resp.choices[0].message.content or "").strip()
    except Exception as e:
        return {"_error": f"vision API failed: {e}"}

    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        return {"_error": f"failed to parse vision JSON: {e}", "raw": text}


def build_constraints_snippet(token: dict) -> dict:
    """Produce ready-to-use --constraints / --avoid strings."""
    parts: list[str] = []
    avoid_parts: list[str] = []

    palette = token.get("palette", [])
    if palette:
        dominants = [c["hex"] for c in palette if c.get("role_guess") == "dominant"]
        accents = [c["hex"] for c in palette if c.get("role_guess") == "accent"]
        if dominants:
            parts.append(f"dominant color {' / '.join(dominants)}")
        if accents:
            parts.append(f"accent color {' / '.join(accents)}")
        avoid_parts.append("color palettes outside the inherited token")

    geo = token.get("geometry", {})
    if geo.get("complexity_label") == "low_complexity":
        parts.append("disciplined low-complexity composition with generous whitespace")
    elif geo.get("complexity_label") == "high_complexity":
        parts.append("dense expressive composition matching reference")
    if geo.get("luminance_label"):
        parts.append(f"{geo['luminance_label']} overall luminance")

    vision = token.get("vision", {})
    if isinstance(vision, dict) and "mood_keywords" in vision:
        parts.append("mood: " + ", ".join(vision["mood_keywords"]))
    if isinstance(vision, dict) and "lighting_type" in vision:
        parts.append(f"lighting: {vision['lighting_type']}")
    if isinstance(vision, dict) and "composition_skeleton" in vision:
        parts.append(f"composition: {vision['composition_skeleton']}")
    if isinstance(vision, dict) and vision.get("do_not_inherit"):
        avoid_parts.append(vision["do_not_inherit"])

    return {
        "constraints": "; ".join(parts) if parts else "(no extractable constraints)",
        "avoid": "; ".join(avoid_parts) if avoid_parts else "(no inferred avoids)",
    }


def main() -> int:
    args = parse_args()
    image_path = Path(args.image)
    if not image_path.exists():
        print(f"[error] Image not found: {image_path}", file=sys.stderr)
        return 1

    print(f"[info] Extracting style from: {image_path}")

    token: dict = {"source_image": str(image_path)}
    palette = extract_colors_pillow(image_path, args.num_colors)
    token["palette"] = palette
    if palette and palette[0].get("_error"):
        print(f"[warn] {palette[0]['_error']}", file=sys.stderr)

    geometry = compute_image_geometry(image_path)
    token["geometry"] = geometry
    if "_error" in geometry:
        print(f"[warn] {geometry['_error']}", file=sys.stderr)

    if args.use_vision:
        print(f"[info] Calling vision model {args.vision_model} ...")
        vision = call_vision_for_style(args, image_path)
        token["vision"] = vision
        if "_error" in vision:
            print(f"[warn] vision: {vision['_error']}", file=sys.stderr)

    snippet = build_constraints_snippet(token)
    token["cli_snippet"] = snippet

    print()
    print(json.dumps(token, ensure_ascii=False, indent=2))

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(token, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n[ok] Style token written to: {out_path}")

    if args.as_cli_args:
        print()
        print("=" * 60)
        print("Ready-to-use design_image.py snippet:")
        print("=" * 60)
        print(f'  --constraints "{snippet["constraints"]}" \\')
        print(f'  --avoid       "{snippet["avoid"]}"')
        print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
