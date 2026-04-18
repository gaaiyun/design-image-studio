# design-image-studio 案例库

每个子目录是一个真实场景案例，包含：
- `brief.md` — 完整需求 brief
- `commands.md` — 一步步可复制粘贴的命令
- `expected.md` — 预期产出和评分

跑通其中任何一个案例都能验证完整工作流是否正常。

## 案例清单

| 案例 | 任务类型 | 适合学习什么 |
|---|---|---|
| [`case-poster-ai-camp/`](./case-poster-ai-camp/) | poster | 完整五阶段流程 + 三方向探索 + verify 闭环 |
| [`case-product-cup/`](./case-product-cup/) | product | 产品图 + 风格继承（用 style_extract） |
| [`case-ppt-cover/`](./case-ppt-cover/) | ppt | PPT 封面，留出标题区，安全区策略 |

## 通用约定

每个 case 推荐用法：

```powershell
cd "g:\design agent\design-image-studio"

# 1. 阅读 brief
notepad examples\case-xxx\brief.md

# 2. 复制 commands.md 里的命令逐步跑

# 3. 自己跑完后对照 expected.md 检查产出
```

每个 case 都假定你已经：
- 装好依赖（`pip install -r requirements.txt`）
- 配好 `.env`（`ARK_API_KEY=...`）
- 知道工作区在 `g:\design agent\design-image-studio`

如果你**没有 API Key**，只能跑到 `--prompt-only` 这步看到设计推理，看不到真实图。
