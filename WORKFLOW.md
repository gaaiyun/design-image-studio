# 五阶段工作流

把"出一张图"拆成五个阶段，是为了解决一个具体问题：

**模糊需求 + 一次性 prompt = generic 输出**。

这套流程不是教条。简单需求一步直出就够了。但当你做的是给客户看的稿、给老板汇报的封面、要投放的海报，每个阶段都能挡掉一类问题。

```
brainstorming → plan → generate → verify → iterate
```

---

## 这套流程从哪来

两个来源：

**Claude Design 设计系统提示词**（上游设计哲学）  
让我意识到：模型不是不会做设计，是没人告诉它"先想清楚再下笔"。Anthropic 在系统提示词里反复强调的几件事——从用途和受众开始、建立连贯视觉系统、用一个 hero idea 而不是堆元素、把留白当成设计决策、避免 AI 套路——本质上是设计师做项目时会下意识做的事。

**[obra/superpowers](https://github.com/obra/superpowers) 的工程方法论**（流程纪律）  
Jesse Vincent 这套 Skills 是给 coding agent 用的，但里面的几个核心思想拿到设计场景同样成立：
- `brainstorming` 在动手前先问清楚需求
- `writing-plans` 把不确定性变成可对比的方案
- `verification-before-completion` 在交付前必须验证
- `dispatching-parallel-agents` 多方向并行探索而不是串行试错
- `receiving-code-review` 把评审反馈结构化吸收

把两者合起来，得到这套五阶段：每一阶段对应一个工具，每一阶段都有"什么时候跳过"的明确条件。

---

## 阶段 1：brainstorming（需求澄清）

**何时跳过**：用户已经给了明确 brief（用途、受众、品牌锚点、必须元素、避免元素都齐了）。

**何时使用**：用户只说了"帮我做张海报"。

**用什么**：[`BRAINSTORM.md`](./BRAINSTORM.md) 里的核心五问 + 进阶五问。无脚本，纯模板。

**核心五问**：
1. 用途（在哪里用、什么场景）
2. 目标受众（谁会看到）
3. 一句话核心信息
4. 必须出现的元素
5. 必须避免的元素

**为什么这五个问题**：这是把"设计 brief"和"用户随口说的需求"区分开的最小集合。少了任何一个，下游阶段都会不可避免地往 generic 滑。

**反模式**：
- 用户说一句"做张海报"就直接跑 `design_image.py`，结果必然 generic
- 跳过 Q5 (avoid)，生成完了才发现一堆 AI 套路要重做
- 五个问题都问完才动手；如果用户没耐心，至少抓住 Q1 + Q2 + Q4

---

## 阶段 2：plan（方向探索）

**何时跳过**：用户已经明确指定方向（"做个克制商务风" / "想要冲击力强一点"）。

**何时使用**：用户没说方向，或者你不确定。

**用什么**：

```bash
python scripts/multi_direction.py \
  --task poster \
  --brief "你的 brief" \
  --quality draft \
  --aspect 3:4 \
  --output-dir outputs
```

跑完产物：
```
outputs/multi-direction-<timestamp>/
├── compare.md              # 三方向并排对比
├── conservative.json       # 完整三层产物
├── balanced.json
└── bold.json
```

**为什么默认 draft 质量**：方向探索阶段不是要看完美图，是要看"哪个方向对路"。draft 一张约 ¥0.02，三张 ¥0.06，比反复试 final 便宜十倍。

**为什么不只跑一个方向让用户给反馈**：因为人对设计方向的判断**视觉化之后比文字描述准得多**。一张图 + 一句"这个方向"，比一段"我想要那种克制但又带点张力又不能太冷淡"的文字精确得多。

加 `--generate` 才真出图。不加就是 dry-run，只输出 prompt 对比，不烧 API。

---

## 阶段 3：generate（生图）

**主入口**：`scripts/design_image.py`

```bash
python scripts/design_image.py \
  --task poster \
  --brief "..." \
  --direction balanced \
  --aspect 3:4 \
  --quality final \
  --output outputs/poster.png
```

**这个脚本做了什么**：把 brief 编译成三层 →

```
brief (一句话) 
  ↓ make_design_reasoning
[design_reasoning]   完整 JSON，包含 communication_goal / brand_strategy / 
                     visual_system / hierarchy / safe_zone / lighting / 
                     palette / detail_density / anti_filler / anti_slop / 
                     task_constraints / global_directives ...
  ↓ compile_design_brief  
[compiled_brief]     压缩后的 JSON，只保留对生图有用的字段
  ↓ build_prompt
[final prompt]       一段英文，发给 Seedream
```

如果用户加了 `--prompt-only`，就停在这里打印三层产物，不调 API。这是验证设计编译是否生效的最快途径。

**核心设计决策**：

- 默认模型 `doubao-seedream-5-0-lite-260128`（lite 版而不是 pro 版）。lite 0.04 元/张，pro 0.06 元/张，质量差异在 90% 场景下肉眼难以分辨。
- direction 影响的不是单个色板或风格，而是 visual_system / energy / composition / palette / detail_density 五个维度同时偏移
- task 影响的是 default aspect 和 task_constraints / task_avoid 两个字段

---

## 阶段 4：verify（评估）

**何时跳过**：自己玩玩、prototype。

**何时使用**：要给别人看的、要交付的。

**用什么**：

```bash
python scripts/verify_image.py \
  --image v1.png --task poster \
  --brief "原 brief" --brand-color "#1A6FF7" \
  --threshold 7.5 --output v1.verify.md
```

**评估维度（7 项加权）**：

| 维度 | 权重 | 检测什么 |
|---|---|---|
| AI 套路 (anti-slop) | 2.0 | 紫蓝渐变、HUD、赛博朋克、emoji 装饰、generic stock |
| 层级 (hierarchy) | 2.0 | 是否一个 hero，secondary 是否抢戏 |
| 留白 (whitespace) | 1.5 | 是否预留 text-safe zone |
| 色彩纪律 (palette) | 1.5 | 是否限制在 1 主 + 1 强调 + 中性，避免彩虹 |
| 文字可读性 | 1.0 | 中文文字是否被扭曲 |
| 品牌契合 | 1.0 | 品牌色是否真被用到 |
| 填充物 (anti-filler) | 1.0 | 装饰元素是否多余 |

**为什么这七个维度**：前两个是"出不出片的根基"（套路 + 层级），所以 2.0 权；中间两个是"看起来专业不专业"（留白 + 色彩），1.5 权；后三个是"细节合不合格"（文字 + 品牌 + 填充），1.0 权。

**为什么用 doubao-vision 而不是其他 VLM**：和生图模型同公司，避免引入新的 API key 配置；vision-pro 对中文设计语境更熟。

**已知偏倚**：doubao-vision 评 doubao 自家 Seedream 生的图，可能偏宽松。正式比稿建议至少加一个第三方 VLM 交叉验证。

---

## 阶段 5：iterate（迭代）

**用什么**：`scripts/session.py` 管理整个项目的迭代历史。

**目录约定**：

```
outputs/
└── <session-name>/
    ├── manifest.json                # 元数据 + iterations 列表
    ├── CHANGELOG.md                 # 自动追加的人读历史
    ├── v1.png                       # 第一版
    ├── v1.verify.md                 # 第一版评估
    ├── v2.png
    ├── v2.verify.md
    └── final.png                    # promote 时拷贝
```

**典型迭代脚本**：

```bash
# 创建 session
python scripts/session.py init my-poster \
  --brief "..." --task poster --aspect 3:4 \
  --brand "主色 #1A6FF7"

# 第一版
python scripts/design_image.py ... --output outputs/my-poster/v1.png
python scripts/verify_image.py --image outputs/my-poster/v1.png ... \
  --output outputs/my-poster/v1.verify.md
python scripts/session.py add my-poster --version v1 \
  --image outputs/my-poster/v1.png \
  --verify outputs/my-poster/v1.verify.md \
  --note "首版，bold 方向" --score 6.5

# 看 v1.verify.md 里的 iterate_suggestions，调整 brief
# 第二版
python scripts/design_image.py ... \
  --constraints "原约束 + verify 建议的新约束" \
  --output outputs/my-poster/v2.png
python scripts/verify_image.py --image outputs/my-poster/v2.png ... \
  --output outputs/my-poster/v2.verify.md
python scripts/session.py add my-poster --version v2 \
  --image outputs/my-poster/v2.png \
  --verify outputs/my-poster/v2.verify.md \
  --note "加严格 #1A6FF7 单色调约束" --score 8.2

# 通过验收，定稿
python scripts/session.py promote my-poster --version v2
```

**两种迭代模式**：

- **微调**：把 verify 报告里的 `iterate_suggestions` 追加到原命令的 `--constraints` 或 `--avoid`，其他参数不变
- **重做**：换 `--direction`，或者重新走阶段 2 探索新方向

**什么时候该停**：
- v_n 加权分 ≥ threshold（通常 7.5），且关键维度（hierarchy / brand_alignment）≥ 8
- 或者迭代了 4-5 版还没达标，**这通常是 brief 本身有问题**——回到阶段 1 重审需求，比继续迭代有效

---

## 跨阶段约束（来自 superpowers 的工程纪律迁移）

### verification-before-completion

永远在交付前跑一次 verify。不要因为"看起来挺好"就跳过。verify 报告里那七个维度的打分，是把"主观感觉"转成"可对比数字"的工具。

### test-driven-development

阶段 1 的 brief 就是"测试用例"——明确写出验收标准（必须有标题位、主色必须 #1A6FF7、绝不能出现紫蓝渐变）；阶段 4 的 verify 就是"断言"——客观打分。

### dispatching-parallel-agents

`multi_direction.py` 一次跑三方向就是这个思想的具象化：让 AI 并行探索而不是串行 try-and-error。机器时间便宜，人类决策时间贵。

---

## 跳过条件速查

| 场景 | 推荐流程 |
|---|---|
| 老用户、明确 brief、要 1 张 | 直接 generate（跳 1+2） |
| 新用户、模糊 brief、要正稿 | 完整 5 阶段 |
| 探索性创意 | 重点 1+2，verify 可选 |
| 批量生成（一组 PPT 配图） | 1 → 2（选定一个方向）→ 多次 generate → 每张 verify |
| 命题作文（指定品牌） | 1（提取品牌）→ 3 → 4（必做品牌契合）→ 5 |
| 客户给了参考图 | 加阶段 3.5：`style_extract.py` 提取 token，注入下游 |

---

## 命令速查

```bash
# Stage 1：纯文档
cat BRAINSTORM.md

# Stage 2：三方向探索
python scripts/multi_direction.py --task poster --brief "..." --quality draft

# Stage 3：单方向生图
python scripts/design_image.py --task poster --brief "..." \
  --direction balanced --quality final --output v1.png

# Stage 4：评估
python scripts/verify_image.py --image v1.png --task poster \
  --threshold 7.5 --output v1.verify.md

# Stage 5：session 管理
python scripts/session.py init <name> --brief "..."
python scripts/session.py add <name> --version v1 --note "..." --score 6.5
python scripts/session.py promote <name> --version v2
```

或者用统一 CLI：

```bash
design-studio plan --task poster --brief "..."
design-studio gen  --task poster --brief "..." --direction balanced
design-studio verify --image v1.png --task poster
design-studio session init <name> --brief "..."
```
