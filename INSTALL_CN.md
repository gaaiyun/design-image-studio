# Design Image Studio — 中文安装与使用指南

> 本指南面向 **Windows + PowerShell** 用户，已经把这个 skill 注册到 Cursor 与 Claude Code 的 skills 系统里。

---

## 目录

1. [项目位置与注册情况](#1-项目位置与注册情况)
2. [环境准备](#2-环境准备)
3. [获取火山方舟 API Key](#3-获取火山方舟-api-key)
4. [配置 .env](#4-配置-env)
5. [无 API Key 验证流程（prompt-only）](#5-无-api-key-验证流程prompt-only)
6. [完整生图测试](#6-完整生图测试)
7. [在 Cursor / Claude Code 里触发 Skill](#7-在-cursor--claude-code-里触发-skill)
8. [常见命令模板](#8-常见命令模板)
9. [五阶段工作流（融合 superpowers）](#9-五阶段工作流融合-superpowers)
10. [故障排查](#10-故障排查)

---

## 1. 项目位置与注册情况

| 路径 | 角色 |
|---|---|
| `g:\design agent\design-image-studio\` | **主项目目录**（开发/编辑都在这里） |
| `C:\Users\gaaiy\.cursor\skills\design-image-studio\` | Cursor 用户级 skill（junction，链接到主目录） |
| `C:\Users\gaaiy\.claude\skills\design-image-studio\` | Claude Code 用户级 skill（junction，链接到主目录） |

> Junction 不占额外空间，编辑主目录文件，两边自动同步。

验证 junction 是否生效：

```powershell
ls C:\Users\gaaiy\.cursor\skills\design-image-studio
ls C:\Users\gaaiy\.claude\skills\design-image-studio
```

两条命令应该都列出 `SKILL.md / scripts / references / assets` 等文件。

---

## 2. 环境准备

需要 Python 3.10+（已验证 Python 3.13.5 可用）。

### 安装依赖

```powershell
cd "g:\design agent\design-image-studio"
pip install -r requirements.txt
```

最小集合：

- `volcengine-python-sdk[ark]` — 火山方舟官方 SDK
- `python-dotenv` — 自动加载 .env
- `pillow` — 可选，本地图像后处理用

### 使用虚拟环境（推荐）

```powershell
cd "g:\design agent\design-image-studio"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## 3. 获取火山方舟 API Key

1. 登录 [火山方舟控制台](https://console.volcengine.com/ark)
2. 左侧 **API Key 管理** → 新建 / 复制 API Key
3. 在 **模型推理** → 选择 `doubao-seedream-5-0-lite-260128`（默认 final 模型）→ 开通
4. （可选）顺便开通 `doubao-seedream-4-0-250828`（draft）和 `doubao-seedream-4-5-251128`（premium）

---

## 4. 配置 .env

```powershell
cd "g:\design agent\design-image-studio"
Copy-Item .env.example .env
notepad .env
```

把 `your_volcengine_ark_api_key` 替换为真实 key 即可。

> `.env` 已经在 `.gitignore` 里，不会被误提交。

如果不想用 .env，也可以临时设置环境变量：

```powershell
$env:ARK_API_KEY = "你的_API_KEY"
```

---

## 5. 无 API Key 验证流程（prompt-only）

这是**不需要 API Key 也能验证 skill 能跑通**的最快方式：

```powershell
cd "g:\design agent\design-image-studio"
python scripts\design_image.py `
  --task poster `
  --brief "为 AI 训练营生成一张高冲击力招生海报，强调速度、增长、实战" `
  --direction balanced `
  --aspect 3:4 `
  --quality final `
  --prompt-only
```

成功的话你会看到三层产物依次打印：

```
[design_reasoning]   ← 完整的设计推理（JSON）
[compiled_brief]     ← 压缩后的结构化 brief（JSON）
[prompt]             ← 最终送给图片模型的英文 prompt
[settings]           ← model / size / aspect / direction
```

如果这一步跑通，说明设计编译器正常，剩下只是配 API Key 就能生图。

---

## 6. 完整生图测试

确认 .env 已配置后：

```powershell
cd "g:\design agent\design-image-studio"
python scripts\design_image.py `
  --task poster `
  --brief "为 AI 训练营生成一张高冲击力招生海报，强调速度、增长、实战" `
  --direction balanced `
  --aspect 3:4 `
  --quality final `
  --output ai-training-poster.png
```

成功后图片会保存到当前目录或 `outputs/` 下（取决于 `--output-dir`）。

**先用 draft 试水**（成本约 0.04 元/张，比 final 0.04 便宜）：

```powershell
python scripts\design_image.py `
  --task poster --brief "你的需求" `
  --quality draft --prompt-only
```

确认设计方向 OK 再用 `--quality final` 出正式图。

---

## 7. 在 Cursor / Claude Code 里触发 Skill

Junction 已经链接到两个 IDE 的 skills 目录，所以**直接在对话里说**就行：

### Cursor

```text
用 design-image-studio 帮我生成一张 AI 训练营招生海报，强调速度、增长、实战
```

或：

```text
帮我做一张高端陶瓷咖啡杯的电商首图，温暖晨光，突出釉面质感
```

### Claude Code

同样一句话，Claude 会自动识别 SKILL.md 的 description 并触发。

> Skill 触发的关键词在 SKILL.md 的 frontmatter `description` 里：poster / product / PPT / infographic / teaching diagram 等。

---

## 8. 常见命令模板

### 海报（3:4，最常用）

```powershell
python scripts\design_image.py --task poster `
  --brief "..." --aspect 3:4 --quality final --output poster.png
```

### 商品图（1:1，电商首图）

```powershell
python scripts\design_image.py --task product `
  --brief "..." --aspect 1:1 --quality final --output product.png
```

### PPT 配图（16:9）

```powershell
python scripts\design_image.py --task ppt `
  --brief "..." --aspect 16:9 --quality final --output ppt-cover.png
```

### 信息图（4:3）

```powershell
python scripts\design_image.py --task infographic `
  --brief "..." --aspect 4:3 --quality final --output infographic.png
```

### 教学演示图（16:9）

```powershell
python scripts\design_image.py --task teaching `
  --brief "..." --aspect 16:9 --quality final --output teaching.png
```

### 三方向探索（一次出 conservative + balanced + bold）

```powershell
foreach ($d in 'conservative','balanced','bold') {
  python scripts\design_image.py --task poster `
    --brief "..." --direction $d --quality draft `
    --output "poster-$d.png"
}
```

### 图生图 / 多图融合（提供参考图）

```powershell
python scripts\design_image.py --task product `
  --brief "..." --image .\refs\style-ref.png --quality final `
  --output product-from-ref.png
```

### 预算守卫（单次任务超过 0.5 元自动拦截）

```powershell
python scripts\design_image.py --task poster `
  --brief "..." --budget-limit 0.5 --quality final --output poster.png
```

---

## 9. 五阶段工作流（融合 superpowers）

完整的 brainstorming → plan → generate → verify → iterate 五阶段说明请看 [`WORKFLOW.md`](./WORKFLOW.md)。

下面是每个阶段对应的命令快查：

### 阶段 1：brainstorming（需求澄清）

打开 `BRAINSTORM.md`，按里面的核心五问把模糊需求结构化。无脚本，纯模板。

```powershell
notepad BRAINSTORM.md
```

### 阶段 2：plan（三方向探索）

```powershell
# dry-run（不调用 API，只对比 prompt）
python scripts\multi_direction.py `
  --task poster `
  --brief "AI 训练营招生主题，强调速度、增长、实战" `
  --aspect 3:4 `
  --quality draft

# 实际生图三张（需要 ARK_API_KEY）
python scripts\multi_direction.py `
  --task poster `
  --brief "..." `
  --aspect 3:4 `
  --quality draft `
  --generate
```

输出在 `outputs\multi-direction-<timestamp>\`：
- `compare.md` — 三方向并排对比 + 决策辅助
- `conservative.json / balanced.json / bold.json` — 每个方向完整产物
- 加 `--generate` 时还有三张 `*.png`

### 阶段 3：generate（单方向生图）

参见上文 [§6](#6-完整生图测试) 和 [§8](#8-常见命令模板)。

### 阶段 4：verify（图像评估）

```powershell
# dry-run（看清单不调用 API）
python scripts\verify_image.py --image outputs\poster.png --task poster --dry-run

# 实际打分
python scripts\verify_image.py `
  --image outputs\poster.png `
  --task poster `
  --brief "原始 brief" `
  --brand-color "#1A6FF7" `
  --threshold 7.0 `
  --output outputs\poster.verify.md
```

7 维度加权打分（anti-slop / hierarchy / whitespace / palette / text-legibility / brand-alignment / anti-filler），自动产出修正建议。

退出码：
- `0` = 通过
- `2` = API 调用失败
- `3` = 评分低于阈值（需迭代）

### 阶段 5：iterate（迭代）

按 `verify.md` 报告里的 `iterate_suggestions` 修改 brief / constraints / avoid，再跑 generate。`WORKFLOW.md` 里有 session 目录约定和 CHANGELOG 模板。

---

## 10. 故障排查

### `ARK_API_KEY environment variable not set`

- 检查当前 PowerShell 会话有没有加载 .env
- 临时方案：`$env:ARK_API_KEY = "..."` 然后再跑命令
- 永久方案：`[Environment]::SetEnvironmentVariable("ARK_API_KEY","...","User")`

### `ModuleNotFoundError: No module named 'volcenginesdkarkruntime'`

- `pip install -r requirements.txt`
- 或单独装：`pip install "volcengine-python-sdk[ark]"`

### `prompt-only` 能跑但实际生图报模型不存在 / 401

- 去火山方舟控制台开通对应模型推理服务
- 默认 final 模型：`doubao-seedream-5-0-lite-260128`

### 中文文本被生成出来扭曲

- `references/anti-slop-and-failure-patterns.md` 已说明：信息图/教学图**不要让模型直接生成大量精确小字**
- 解决方案：让模型生成"留白底图"，文字用 PPT/Figma/HTML 后期叠加

### 想看完整设计推理但不想生图

- 加 `--prompt-only` 标志
- 用 `--dry-run` 只估算成本，不真生图

### `verify_image.py` 报错 `openai SDK not installed`

- 早期版本的 requirements.txt 没装 openai，更新后跑：
  ```powershell
  pip install openai>=1.40.0
  ```

### `multi_direction.py` 跑了 3 次都很慢

- 默认 `--quality draft`（每张 0.02-0.04 元）已经是最便宜的；如果还想快，可以缩小 `--directions` 只跑 2 个方向：
  ```powershell
  python scripts\multi_direction.py --task poster --brief "..." --directions balanced bold
  ```

### 删除 junction（如果以后不想注册了）

```powershell
cmd /c rmdir "C:\Users\gaaiy\.cursor\skills\design-image-studio"
cmd /c rmdir "C:\Users\gaaiy\.claude\skills\design-image-studio"
```

> 注意：**rmdir 一个 junction 不会删除被链接的真实目录**，主项目仍然安全留在 `g:\design agent\design-image-studio`。

---

## 附：参考资源

- 上游设计系统提示词来源：[CL4R1T4S/Claude-Design-Sys-Prompt.txt](https://github.com/elder-plinius/CL4R1T4S/blob/main/ANTHROPIC/Claude-Design-Sys-Prompt.txt)
- 原始仓库：[kangarooking/design-image-studio](https://github.com/kangarooking/design-image-studio)
- 火山方舟 Seedream 文档：[ark.cn-beijing.volces.com](https://www.volcengine.com/docs/82379)
