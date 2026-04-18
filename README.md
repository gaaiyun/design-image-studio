# Design Image Studio

把模糊的视觉需求，变成一张能用的设计图。

不是做"AI 美图"，是做**像设计师思考过之后才落笔的图**——海报、电商主图、PPT 配图、信息图。

---

## 这个项目要解决什么

我用过几个国内外的文生图工具，问题都很类似：

模型不弱，弱的是**输入**。

普通 prompt 大概长这样：

> 帮我做一张高级感的咖啡杯电商图，温暖，有质感

模型读完会出图。但你看到的常常是这几种：

- 紫蓝渐变背景 + 看不出材质的杯子 + 模糊的咖啡液面
- 棚拍硬光 + 完美但塑料感的杯子 + 假到不真实的咖啡蒸汽
- 一堆装饰元素拥挤在一起，杯子反而成了配角

不是模型画错了，是**这条 prompt 里没有设计判断**。  
没说用途、没说受众、没说画面安全区、没说要避免什么。  
模型只能瞎猜，猜出来的就是「平均美学」——也就是大家说的"AI 味"。

这个项目把"设计判断"补回到生图链路里。

---

## 它和别人有什么不同

我看到的同类工具大多是 **prompt 模板器**——存几十个写好的 prompt 模板，按场景套。

这套是 **设计编译器**——保留完整的 [Claude 设计系统提示词](https://github.com/elder-plinius/CL4R1T4S/blob/main/ANTHROPIC/Claude-Design-Sys-Prompt.txt)（73KB，没做摘要），让它真的去做设计推理：

```
用户 brief
   ↓
[design_reasoning]   完整设计系统提示词驱动，给出推理
   ↓
[compiled_brief]     压缩成结构化 brief，只保留对生图有用的
   ↓
[final prompt]       翻译成图像模型听得懂的简短 prompt
   ↓
Volcengine Seedream  生图
```

中间几层不是装饰。如果你跑 `--prompt-only`，会看到完整的 design_reasoning 输出——那就是模型实际在思考的设计判断，不是几个风格关键词的堆砌。

---

## 项目演进

这个仓库基于 [@kangarooking/design-image-studio](https://github.com/kangarooking/design-image-studio) 的核心想法（设计编译器思路 + 火山引擎 Seedream 封装），加了一套五阶段工作流，借鉴自 [@obra/superpowers](https://github.com/obra/superpowers) 的工程纪律。

原仓库做的事：
- 保留完整 Claude 设计系统提示词作为"上游设计脑"
- `design_image.py` 把 brief 编译成 design reasoning → compiled brief → image prompt
- `generate.py` 封装火山方舟 Seedream 的调用、重试、成本估算

我在它基础上补的：
- **brainstorming 阶段**：生图前先把模糊需求问清楚（`BRAINSTORM.md`）
- **plan 阶段**：一次跑三个方向（conservative / balanced / bold）做并行探索（`scripts/multi_direction.py`）
- **verify 阶段**：用 doubao-vision 视觉模型自动给生成图打分，包括"AI 味检测"（`scripts/verify_image.py`）
- **iterate 阶段**：session 管理 + CHANGELOG，让多版迭代可追溯（`scripts/session.py`）
- **风格继承**：从一张参考图自动提取色板/构图/光线 token（`scripts/style_extract.py`）
- **统一 CLI**：把所有脚本整合成 `design-studio` 子命令（`scripts/cli.py`）
- 27 个 pytest 单测覆盖核心逻辑

---

## 五阶段工作流

```
brainstorming → plan → generate → verify → iterate
```

不是每次都必须走全流程。**简单需求 + 明确 brief**，跳到 generate 就行；**模糊需求 + 商业产出**，五步都值得走。

| 阶段 | 用什么 | 解决什么问题 |
|---|---|---|
| brainstorming | `BRAINSTORM.md` | 防止模糊需求直接喂给模型导致 generic 输出 |
| plan | `multi_direction.py` | 防止一开始就锁死方向，让模型横向对比让你选 |
| generate | `design_image.py` | 设计编译器，brief → reasoning → prompt → image |
| verify | `verify_image.py` | 防止"看着挺好"就交付，强制按 7 维度打分 |
| iterate | `session.py` | 防止迭代失控，把每版变更和 verify 报告链起来 |

完整逻辑见 [`WORKFLOW.md`](./WORKFLOW.md)。

---

## 30 秒上手

不需要 API Key 也能看到设计编译器在做什么：

```bash
git clone https://github.com/gaaiyun/design-image-studio.git
cd design-image-studio
python scripts/design_image.py \
  --task poster \
  --brief "AI 训练营招生海报，强调速度增长实战" \
  --aspect 3:4 \
  --prompt-only
```

会打印三层产物：
- `[design_reasoning]` 完整 JSON
- `[compiled_brief]` 压缩后的 JSON
- `[prompt]` 最终发给图像模型的 prompt

如果有 [火山方舟](https://console.volcengine.com/ark) API Key，把 `--prompt-only` 去掉、加上 `--output xxx.png` 就直接出图。

---

## 真实生图

```bash
# 1. 装依赖
pip install -r requirements.txt

# 2. 配 API Key
cp .env.example .env
# 编辑 .env，把 ARK_API_KEY 填进去

# 3. 单张生图（约 ¥0.04）
python scripts/design_image.py \
  --task poster \
  --brief "你的需求" \
  --direction balanced \
  --quality final \
  --output v1.png

# 4. 三方向探索（约 ¥0.06，draft 质量）
python scripts/multi_direction.py \
  --task poster --brief "..." --quality draft --generate

# 5. 评估
python scripts/verify_image.py \
  --image v1.png --task poster --threshold 7.5 --output v1.verify.md
```

---

## 装成系统命令

```bash
pip install -e .
design-studio                                  # 看 banner
design-studio plan --task poster --brief "..."
design-studio extract --image ref.jpg --as-cli-args
design-studio session init my-poster --brief "..." --task poster
```

---

## 为什么是火山引擎 Seedream

不是宗教选择，是几个权衡：

1. **中文理解好**：原生 Doubao 系列对中文 brief 理解明显比 Stable Diffusion 系强
2. **价格友好**：draft 0.02 元/张，final 0.04 元/张，premium 0.06-0.10 元/张，对探索性试错友好
3. **支持图生图 + 多图融合**：风格继承功能依赖这点
4. **国内可用**：不用代理就能跑，对国内开发者更现实

如果你想换 OpenAI / Stability / Midjourney，改的主要是 `scripts/generate.py`。`design_image.py` 的设计编译器逻辑跟模型无关。

---

## 项目结构

```
design-image-studio/
├── README.md / SKILL.md                Skill 入口（被 Cursor / Claude Code 自动识别）
├── BRAINSTORM.md                       阶段 1：5 个核心问 + 5 个进阶问
├── WORKFLOW.md                         五阶段工作流总章程
├── INSTALL_CN.md                       Windows 中文安装指南
├── pyproject.toml / requirements.txt
├── demo.ps1                            一键 demo（Windows）
├── scripts/
│   ├── design_image.py                 设计编译器（来自原仓库）
│   ├── generate.py                     Seedream 执行器（来自原仓库）
│   ├── multi_direction.py              并行三方向探索（新增）
│   ├── verify_image.py                 doubao-vision 7 维评估（新增）
│   ├── style_extract.py                参考图风格提取（新增）
│   ├── session.py                      session/CHANGELOG 管理（新增）
│   └── cli.py                          统一子命令入口（新增）
├── references/                         14 个 .md，含完整 73KB Claude 设计系统提示词
├── examples/                           3 个真实案例（poster / product / ppt）
└── tests/                              27 个 pytest 测试
```

---

## 测试

```bash
pip install pytest
python -m pytest tests -v
# 27 passed in ~5s
```

测试覆盖：
- 任务类型 → aspect 自动路由
- direction 选择 → compiled brief 内容显著差异
- quality 选择 → 模型路由
- session 全套 CRUD
- 风格提取的色板/几何识别
- CLI 子命令转发

不覆盖（需要 API Key）：
- 真实生图调用
- doubao-vision 真实评分

---

## 注意事项

**关于"AI 味"自检（verify 阶段）：**

`verify_image.py` 跑的是 doubao-1-5-vision-pro 模型。它对自己家的 Seedream 模型评分可能存在偏倚。如果你做正式比稿对比，建议至少再用一个第三方视觉模型交叉验证。

**关于中文文字渲染：**

国内外所有图像模型对中文小字渲染都不太好。这个项目的处理思路是：**让模型生成留白底图，文字用 PPT/Figma/HTML 后期叠加**。生 brief 时要把 safe-zone 写清楚，verify 阶段会专门检查。

**关于成本：**

完整跑通一个海报案例（plan 三方向 + final + verify + iterate）大约 ¥0.15-0.20。如果只是 dry-run（`--prompt-only`），永远是 0。

---

## License

MIT。详见 [LICENSE](./LICENSE)。

---

## Credits

- 原始设计编译器思路：[@kangarooking/design-image-studio](https://github.com/kangarooking/design-image-studio)（袋鼠帝 AI 客栈）
- Claude 设计系统提示词：[CL4R1T4S](https://github.com/elder-plinius/CL4R1T4S) 镜像
- 工程方法论：[obra/superpowers](https://github.com/obra/superpowers)（Jesse Vincent）
- 图像模型：[火山方舟 Seedream](https://www.volcengine.com/docs/82379)
