# Case: 陶瓷咖啡杯 — 命令脚本（重点演示风格继承）

## 准备：找一张参考图

把你认可的同品类高端电商图（无版权问题的）放到 `examples/case-product-cup/refs/style-ref.jpg`。

> 本案例使用 `assets/demo-poster.png` 作为占位演示。

---

## 阶段 1：从参考图提取风格 token

```powershell
python scripts\style_extract.py `
  --image assets\demo-poster.png `
  --num-colors 5 `
  --output outputs/cup-product/style_token.json `
  --as-cli-args
```

**预期输出（控制台）：**
```
[info] Extracting style from: assets\demo-poster.png

{
  "palette": [
    {"hex": "#556164", "coverage_pct": 35.3, "role_guess": "dominant"},
    {"hex": "#ACCFD5", "coverage_pct": 17.2, "role_guess": "supporting"},
    ...
  ],
  "geometry": {
    "aspect_label": "3:4",
    "luminance_label": "midtone",
    "complexity_label": "low_complexity"
  },
  "cli_snippet": {
    "constraints": "dominant color #556164; ...",
    "avoid": "color palettes outside the inherited token"
  }
}

============================================================
Ready-to-use design_image.py snippet:
============================================================
  --constraints "dominant color #556164; ..."
  --avoid       "color palettes outside the inherited token"
============================================================
```

---

## 阶段 2：用 vision 模型增强（可选，需 ARK_API_KEY）

```powershell
python scripts\style_extract.py `
  --image assets\demo-poster.png `
  --use-vision `
  --output outputs/cup-product/style_token_vision.json
```

会额外补上语义化字段：
- `mood_keywords`
- `lighting_type`
- `composition_skeleton`
- `do_inherit / do_not_inherit`

---

## 阶段 3：基于 token 的 product 生图

把 `cli_snippet` 输出的 constraints/avoid 直接注入：

```powershell
python scripts\design_image.py `
  --task product `
  --brief "高端陶瓷咖啡杯电商首图，温暖晨光，突出釉面质感" `
  --aspect 1:1 `
  --quality final `
  --constraints "dominant color #556164; disciplined low-complexity composition with generous whitespace; midtone overall luminance; hand-thrown ceramic feel" `
  --avoid "color palettes outside the inherited token; harsh studio lighting; multi-product stacking; fake gradient background" `
  --direction balanced `
  --output outputs/cup-product/v1.png
```

---

## 阶段 4：verify

```powershell
python scripts\verify_image.py `
  --image outputs/cup-product/v1.png `
  --task product `
  --brief "高端陶瓷咖啡杯" `
  --threshold 7.5 `
  --output outputs/cup-product/v1.verify.md
```

---

## 关键学习点

风格继承让你能：

1. **批量保持一致**：一组商品图（5 张不同 SKU）共用一份 style_token，视觉风格一致
2. **复用品牌锚点**：把品牌 KV 提取一次，所有衍生图都继承
3. **快速对齐参考**：客户给了一张「就要这种感觉」的图，5 秒钟内提取出可机读约束
