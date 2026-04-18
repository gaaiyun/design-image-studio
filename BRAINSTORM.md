# 阶段 1：brainstorming — 需求澄清模板

> 这份文档是给 AI agent 看的提示，告诉它在跑 `design_image.py` 之前应该先问清楚什么。  
> 也可以人手填，把模糊需求结构化成可以喂给生图脚本的字段集合。

## 核心问题：什么时候要跑这个流程

不是每次都跑。

**直接进 generate 的场景**：
- 用户给的 brief 已经包含用途、受众、品牌、必须/避免元素
- 用户明确说"我就要一张 quick mockup"
- prototype / 内部讨论用

**应该走 brainstorming 的场景**：
- brief 只有一句话："帮我做张海报"
- 涉及"客户"、"印刷"、"投放"、"对外发布"等关键词
- 用户自己也说不清楚要什么

**判断方法**：你 mental simulation 一下，如果不问任何问题就直接跑生图，结果**有大概率会被打回重做**——这就该走 brainstorming。

---

## 1. 任务类型确认

> 决定 `--task` 参数和 `--aspect` 默认比例。

| 任务 | 关键词 | 默认 aspect |
|---|---|---|
| poster | 海报 / 招生 / 活动 / KV / 主视觉 / campaign | 3:4 |
| product | 商品 / 产品 / 电商 / 首图 / 卖点图 / hero | 1:1 |
| ppt | PPT / 幻灯片 / 演讲 / 章节页 / 封面图 | 16:9 |
| infographic | 信息图 / 流程图 / 结构图 / 总结图 | 4:3 |
| teaching | 教学 / 培训 / 课件 / 步骤 / 演示 / demo | 16:9 |

如果用户说不清，按上面的关键词触发。

---

## 2. 核心五问（最少要问完这五个）

### Q1：这张图的**用途**是什么？

例子：
- "发在朋友圈做转化引流"
- "贴在线下展位招聘"
- "PPT 第一页大屏投影"
- "电商详情页第二屏"

**为什么必问**：用途决定了
- **安全区**：是否要留标题位 / CTA 位
- **清晰度要求**：远看（投影）vs 近看（详情页）
- **复杂度上限**：印刷 vs 屏幕，能容纳的细节量不同

### Q2：**目标受众**是谁？

例子：
- "25-35 岁互联网从业者"
- "高客单价咖啡爱好者"
- "大学应届毕业生"

**为什么必问**：受众决定**情绪基调**——
- 专业冷静（B2B、年报）
- 活泼跳跃（C2C、年轻向）
- 高级克制（奢侈品、文化机构）
- 学生气（教育、活动）

不同基调对应完全不同的 visual_system / mood / palette。

### Q3：有没有**品牌锚点**？

三选一确认：
- **有现成的 LOGO / 主色 / 字体规范** → 让用户上传或描述（"主色 #1A6FF7，字体偏几何感"）
- **有想要参考的图**（参考图、风格图、竞品图）→ 上传，用 `style_extract.py` 自动提取色板和构图
- **都没有** → 不强求，直接进入 Q4，让 design-image-studio 自动 commit 到一个连贯方向

**为什么必问**：有锚点 → 可以走 `--image` 图生图模式或注入 style token；没锚点 → 默认 `balanced` 方向，避免"风格平均化"导致 generic。

### Q4：**必须出现**的元素？

例子：
- "必须有 LOGO 和 slogan 留位"
- "必须出现产品本体"
- "必须有人物形象"
- "必须留出顶部 1/3 给标题"

**为什么必问**：决定 hero concept。一张图只能有一个 hero，多个必须元素需要明确主次。如果用户列了 5 件必须元素，这张图大概率会失败——你需要反过来问"如果只能保留 2 件，留哪 2 件？"

### Q5：**绝对要避免**的元素？

例子：
- "不要紫蓝渐变"
- "不要 emoji"
- "不要 generic stock 摆拍"
- "不要 AI 风格的赛博朋克"
- "不要满版构图"

**为什么必问**：这条直接进 `--avoid` 参数，是 anti-slop 规则的第一道闸。如果不问，模型会按"安全平均"输出，那些就是大家说的 AI 味的来源。

---

## 3. 进阶五问（模糊时再问）

### Q6：倾向哪种**风格方向**？

- conservative（克制、刊物感、商务）
- balanced（平衡、editorial、premium，默认）
- bold（大胆、戏剧性、高对比）
- 不确定 → 用 `multi_direction.py` 一次出三个对比看

### Q7：比例 / 尺寸有要求吗？

- 海报印刷 → 3:4 或 2:3
- 朋友圈封面 → 1:1
- PPT / 视频封面 → 16:9
- 抖音 / 小红书竖屏 → 9:16
- 不确定 → 用 task 默认值

### Q8：预算 / 数量怎么定？

- 探索期：用 `--quality draft` 跑多张（约 ¥0.02-0.04 / 张）
- 出正稿：`--quality final`（约 ¥0.04 / 张）
- 重点项目：`--quality premium`（约 ¥0.06-0.10 / 张）

### Q9：要不要**留文字位**？

- 海报 → 需要标题位 + CTA 位
- PPT 封面 → 需要大块标题区
- 商品图 → 一般不留（文字另叠）

这个会进入 `safe_zone` 策略，是 anti-slop 评分里 whitespace 维度的核心。

### Q10：**使用场景的物理介质**？

- 屏幕看 → 高对比、深色背景 OK
- 印刷出来 → 避免大面积纯黑、注意 CMYK 失真
- 投影到大屏 → 字体加粗、避免细节
- 印在杯子 / T 恤等周边 → 极简、矢量化思维

---

## 4. 完成度检查清单

在调用 `design_image.py` 之前，确认下面字段都有了：

```yaml
task:        ____________     # Q1
brief:       ____________     # Q2 + Q4 综合，写一句话
audience:    ____________     # Q2
usage:       ____________     # Q1
brand:       ____________     # Q3（无则填 "no brand"）
style:       ____________     # Q6（默认 balanced）
constraints: ____________     # Q4 必须出现的
avoid:       ____________     # Q5 必须避免的
aspect:      ____________     # Q7
quality:     ____________     # Q8（默认 final）
safe_zone:   ____________     # Q9
```

如果有任何字段是空的，**别强行跑**——往回再问一轮，比生成完发现方向不对再重做便宜得多。

---

## 5. 一键转换为命令

把上面字段填进下面模板，复制粘贴：

### Bash / macOS / Linux

```bash
python scripts/design_image.py \
  --task <task> \
  --brief "<brief>" \
  --audience "<audience>" \
  --usage "<usage>" \
  --brand "<brand>" \
  --direction <balanced|conservative|bold> \
  --constraints "<constraints>" \
  --avoid "<avoid>" \
  --aspect <aspect> \
  --quality <quality> \
  --output <filename>.png
```

### PowerShell / Windows

```powershell
python scripts\design_image.py `
  --task <task> `
  --brief "<brief>" `
  --audience "<audience>" `
  --usage "<usage>" `
  --brand "<brand>" `
  --direction <balanced|conservative|bold> `
  --constraints "<constraints>" `
  --avoid "<avoid>" `
  --aspect <aspect> `
  --quality <quality> `
  --output <filename>.png
```

---

## 6. 一个完整对话示例

> **用户**：帮我做张海报。
>
> **AI**：好的，先快速对几个关键信息：
> 1. 海报用在哪里？（线下展位 / 朋友圈 / 公众号封面 / 印刷）
> 2. 目标看的是谁？
> 3. 一句话核心信息是什么？
> 4. 有现成 LOGO 和品牌色吗？
> 5. 一定不要出现什么？

> **用户**：朋友圈，目标是 25-30 岁职场人，主题是 "AI 训练营招生"，主色 #1A6FF7，不要紫蓝渐变。

> **AI**：明白。三个细节再确认一下：
> - 比例 1:1（朋友圈封面用）还是 3:4（朋友圈大图）？
> - 顶部要不要留出标题位？
> - 现在不确定方向，要不要我跑三方向对比让你选？
>
> 如果都按默认（1:1 / 留标题位 / 三方向对比），我直接开始：

```powershell
python scripts\multi_direction.py `
  --task poster `
  --brief "AI 训练营招生主题，强调速度、增长、实战，目标 25-30 岁职场人" `
  --brand "主色 #1A6FF7" `
  --constraints "顶部 1/3 留标题位" `
  --avoid "紫蓝渐变, generic stock 摆拍, emoji 装饰" `
  --aspect 1:1 `
  --quality draft
```

---

## 反模式速查

| 反模式 | 为什么不好 |
|---|---|
| 跳过 brainstorming 直接跑生图 | 必出 generic 结果，浪费 API |
| 跳过 Q5（avoid）只问 Q1-Q4 | 生成完才发现一堆 AI 套路要重做 |
| 五个核心问题都要问完才动手 | 用户没耐心；至少抓住 Q1+Q2+Q4 三个最关键的 |
| 用户说"我都行你看着办" | 不能让 AI 替用户做品牌决策；至少澄清"主色 + 风格倾向"两个 |
| 把 brainstorm 结果写得很长再喂给 generate | brief 长不等于好；用 `--brief` 一句话压缩，复杂细节放 `--constraints` 和 `--avoid` |
