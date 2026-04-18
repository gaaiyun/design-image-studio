# Case: AI 训练营海报 — 预期产出

## 阶段 2 (plan) 预期

跑完 `multi_direction.py` 后应该看到：

```
outputs/case-ai-camp/multi-direction-<timestamp>/
├── compare.md
├── conservative.json
├── balanced.json
└── bold.json
```

**`compare.md` 应该包含：**
- 元数据（task=poster, aspect=3:4, brief 完整呈现）
- 三方向并排对比表（mood / composition / palette / detail_density）
- 每方向的完整 final prompt
- Decision Helper 决策建议

**关键观察点：**
- 三方向的 `mood` 字段必须显著不同
  - conservative: "controlled, composed, authoritative"
  - balanced: "energetic but disciplined"
  - bold: "ambitious, high-energy, vivid"
- 三方向的 `composition_bias` 必须显著不同

## 阶段 3 (generate) 预期

成功跑完后：
- `outputs/ai-camp-poster/v1.png` 存在
- `outputs/ai-camp-poster/manifest.json` 包含一条 v1 iteration 记录
- `outputs/ai-camp-poster/CHANGELOG.md` 包含 v1 段落

**v1 图像的预期感官特征（bold 方向）：**
- 主体明确（不是元素堆叠）
- 顶部留出明显空白（标题位）
- 至少 50% 画面体现 #1A6FF7 系蓝色
- 不出现紫色渐变

## 阶段 4 (verify) 预期

`v1.verify.md` 应该包含：

```markdown
# Image Verification Report
- Weighted score: X.X / 10
- Verdict: PASS / FAIL / BORDERLINE

## Scores
| Dimension | Score | Comment |
|---|---|---|
| anti_slop | ... |
| hierarchy | ... |
| whitespace | ... |
| palette | ... | 必须特别检查是否真的体现了 #1A6FF7 |
| ... |

## Iterate Suggestions
- 具体的 prompt delta 建议
```

**典型 v1 失败模式（也是为什么需要 iterate）：**
- palette 5-6 分：模型自由发挥引入了多个非品牌色
- text_legibility 4-5 分：模型试图渲染中文标题，结果扭曲
  - 解决方案：明确告诉模型「leave clean text-safe zone, do not render text」

## 阶段 5 (iterate) 预期

v2 相对 v1 应该：
- palette 分数提升 ≥ 1 分
- 整体加权分 ≥ 7.5（达到 promote 标准）

如果 v2 仍不达标：
- v3 改方向（从 bold 换 balanced）
- v3 仍不达标：回到阶段 1 重审 brief

## 跑通整个 case 的成本估算

| 阶段 | 调用次数 | 单价 | 小计 |
|---|---|---|---|
| 阶段 2 三方向（draft） | 3 | ~0.02 | ~0.06 元 |
| 阶段 3 v1 (final) | 1 | ~0.04 | ~0.04 元 |
| 阶段 4 verify | 1 | ~0.005 (vision lite) | ~0.005 元 |
| 阶段 5 v2 (final) | 1 | ~0.04 | ~0.04 元 |
| 阶段 5 verify | 1 | ~0.005 | ~0.005 元 |
| **合计** | | | **约 ¥0.15** |

完整跑通一个高质量海报案例不到 0.2 元。
