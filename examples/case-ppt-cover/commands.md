# Case: PPT 封面 — 命令脚本

## 一步到位（已知方向 = bold）

```powershell
python scripts\design_image.py `
  --task ppt `
  --brief "2026 公司年度战略发布会封面：AI-Native Operating，强调 AI 原生 + 全员武装 + 速度感" `
  --audience "全员 + 客户代表，大屏投影" `
  --usage "16:9 大屏投影封面" `
  --brand "深蓝 #0B2450 + 亮橙 #FF6B35" `
  --constraints "保留至少 40% 画面给标题位（左上区域空白），主体偏右下" `
  --avoid "渲染任何文字, 满版构图, 抽象到远看认不出主体, 紫蓝渐变" `
  --direction bold `
  --aspect 16:9 `
  --quality final `
  --output outputs/ppt-cover/v1.png
```

## 用 plan 阶段先探索（如果不确定方向）

```powershell
python scripts\multi_direction.py `
  --task ppt `
  --brief "2026 公司年度战略发布会封面" `
  --aspect 16:9 `
  --quality draft `
  --brand "深蓝 #0B2450 + 亮橙 #FF6B35" `
  --constraints "左上 40% 留标题位" `
  --output-dir outputs/ppt-cover
```

## verify

```powershell
python scripts\verify_image.py `
  --image outputs/ppt-cover/v1.png `
  --task ppt `
  --brief "AI-Native Operating 封面" `
  --brand-color "#0B2450" `
  --threshold 8.0 `
  --output outputs/ppt-cover/v1.verify.md
```

注意 PPT 任务的 threshold 设到 8.0（比 poster 的 7.5 高），因为 PPT 上大屏要求更高。

## 关键学习点

- PPT 配图的本质是「**带视觉重心的留白**」，不是塞满
- safe-zone 在 brief 里要写清楚：屏幕的哪一区域留给标题
- bold 方向适合发布会等强叙事场合，conservative 适合财报/年报
