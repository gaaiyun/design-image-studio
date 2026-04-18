# Case: AI 训练营招生海报 — 命令脚本

> 推荐顺序执行；每一步都用 `python scripts/<name>.py` 形式，已配好 entry point 也可以用 `design-studio <subcmd>`。

---

## 阶段 1：brainstorming（无脚本）

直接读 [`brief.md`](./brief.md) 按结构填字段。本案例的 brief 已经填好。

---

## 阶段 2：plan — 三方向探索

```powershell
python scripts\multi_direction.py `
  --task poster `
  --brief "AI 训练营招生主题：7 天速成 AI 工作流，让工作效率翻倍。目标 25-30 岁职场人。" `
  --aspect 3:4 `
  --quality draft `
  --brand "主色 #1A6FF7" `
  --avoid "紫蓝渐变, emoji 装饰, 假玻璃质感, generic stock 摆拍" `
  --output-dir outputs/case-ai-camp
```

> 不加 `--generate` 默认 dry-run，会输出三方向的 design_reasoning + compiled_brief + final_prompt 对比报告，**不烧 API**。

加 `--generate` 才真实出图（draft 质量约 0.06 元 × 3 = 0.18 元）：

```powershell
# 实际生图三张
python scripts\multi_direction.py `
  --task poster --brief "..." --aspect 3:4 --quality draft `
  --brand "主色 #1A6FF7" --avoid "紫蓝渐变..." `
  --output-dir outputs/case-ai-camp `
  --generate
```

打开 `outputs/case-ai-camp/multi-direction-<timestamp>/compare.md` 看对比。

---

## 阶段 3：generate — 选定方向出正稿

假设阶段 2 选中了 `bold` 方向：

```powershell
# 创建 session
python scripts\session.py init ai-camp-poster `
  --brief "AI 训练营招生主题：7 天速成 AI 工作流" `
  --task poster --aspect 3:4 `
  --audience "25-30 岁互联网职场人" `
  --brand "主色 #1A6FF7"

# 生成 v1（final 质量约 0.04 元）
python scripts\design_image.py `
  --task poster `
  --brief "AI 训练营招生主题：7 天速成 AI 工作流，让工作效率翻倍。" `
  --audience "25-30 岁职场人" `
  --brand "主色 #1A6FF7, 几何无衬线字体" `
  --constraints "顶部 1/3 留标题位，底部 1/8 留 CTA 位" `
  --avoid "紫蓝渐变, emoji 装饰, 假玻璃质感, generic stock 摆拍" `
  --direction bold `
  --aspect 3:4 `
  --quality final `
  --output outputs/ai-camp-poster/v1.png

# 记录到 session
python scripts\session.py add ai-camp-poster --version v1 `
  --image outputs/ai-camp-poster/v1.png `
  --note "首版，bold 方向"
```

---

## 阶段 4：verify — 评估打分

```powershell
python scripts\verify_image.py `
  --image outputs/ai-camp-poster/v1.png `
  --task poster `
  --brief "AI 训练营招生海报" `
  --brand-color "#1A6FF7" `
  --threshold 7.5 `
  --output outputs/ai-camp-poster/v1.verify.md

# 把分数和报告路径补回 session
# (verify_image.py 会从加权分给出 PASS/FAIL，可以从 v1.verify.md 抓出来)
python scripts\session.py add ai-camp-poster --version v1.verify `
  --verify outputs/ai-camp-poster/v1.verify.md `
  --note "v1 verify 报告"
```

---

## 阶段 5：iterate — 根据 verify 报告修正

读 `v1.verify.md` 里的 `iterate_suggestions`，假设它说：
> palette 5 分太低，建议加 'monochrome blue tone, hex 1A6FF7' 约束

那么 v2 就这样跑：

```powershell
python scripts\design_image.py `
  --task poster `
  --brief "AI 训练营招生主题：7 天速成 AI 工作流" `
  --audience "25-30 岁职场人" `
  --brand "主色 #1A6FF7" `
  --constraints "顶部 1/3 留标题位; monochrome blue tone, strict #1A6FF7" `
  --avoid "紫蓝渐变, emoji, 假玻璃, stock 摆拍, 任何非 #1A6FF7 系色相" `
  --direction bold --aspect 3:4 --quality final `
  --output outputs/ai-camp-poster/v2.png

python scripts\verify_image.py `
  --image outputs/ai-camp-poster/v2.png `
  --task poster --brand-color "#1A6FF7" --threshold 7.5 `
  --output outputs/ai-camp-poster/v2.verify.md

python scripts\session.py add ai-camp-poster --version v2 `
  --image outputs/ai-camp-poster/v2.png `
  --verify outputs/ai-camp-poster/v2.verify.md `
  --note "加严格 #1A6FF7 单色调约束 + 移除非品牌色色相" --score 8.2
```

如果 v2 通过验收：

```powershell
python scripts\session.py promote ai-camp-poster --version v2
```

`outputs/ai-camp-poster/final.png` 就是定稿。

---

## 一键查看历史

```powershell
python scripts\session.py show ai-camp-poster
```
