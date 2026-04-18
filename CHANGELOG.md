# Changelog

记录这个 fork 相对于上游的演进。

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号沿用语义化版本（[SemVer](https://semver.org/lang/zh-CN/)）。

---

## [0.2.0] — 2026-04-19

把单步生图扩展成五阶段闭环，加上工程化基础设施。

### Added

**新增脚本**：
- `scripts/multi_direction.py` — 阶段 2：一次跑 conservative / balanced / bold 三方向并行探索，自动产出 Markdown 对比报告
- `scripts/verify_image.py` — 阶段 4：用 doubao-vision 视觉模型按 7 维度（anti-slop / hierarchy / whitespace / palette / text-legibility / brand-alignment / anti-filler）加权打分，附 iterate 修正建议
- `scripts/style_extract.py` — 风格继承：用 Pillow 算法提取色板/几何/复杂度/亮度，可选 `--use-vision` 用 doubao-vision 补语义化描述
- `scripts/session.py` — 阶段 5：session 管理器（init/list/show/add/promote），自动维护 manifest.json + CHANGELOG.md
- `scripts/cli.py` — 统一子命令入口，把上面四个 + design_image + brainstorm 整合成 `design-studio` 命令风格

**新增文档**：
- `BRAINSTORM.md` — 阶段 1 需求澄清模板，5 个核心问 + 5 个进阶问 + 完成度清单
- `WORKFLOW.md` — 五阶段工作流总章程，含跳过条件、设计哲学来源、工程纪律迁移
- `INSTALL_CN.md` — Windows + PowerShell 用户的中文安装/使用指南
- `CHANGELOG.md` — 本文件
- `examples/case-poster-ai-camp/` — 完整五阶段案例（含成本估算 ~¥0.15）
- `examples/case-product-cup/` — 风格继承案例
- `examples/case-ppt-cover/` — PPT safe-zone 案例

**新增工程基础设施**：
- `pyproject.toml` — 现代化项目配置 + `design-studio` entry point + ruff + pytest 配置
- `tests/` — 27 个 pytest 单测（test_design_image / test_session / test_style_extract / test_cli），3-5 秒跑完
- `demo.ps1` — Windows PowerShell 一键 demo 脚本，支持 dry-run 和真实生图

### Changed

- `requirements.txt` — 加上 `openai>=1.40.0`（verify_image.py 调用 doubao-vision 用 OpenAI 兼容客户端）和 `python-dotenv` / `pillow`
- `.env.example` — 增加注释、加上预算/输出/日志/成本可选变量
- `.gitignore` — 加上 `outputs/` `.env` `.design-studio/` 等

### Design Decisions

记录几个争议性的决策，方便后人 review：

1. **为什么不直接修改 `design_image.py` 让它支持五阶段，而是新建脚本？**  
   `design_image.py` 是上游的核心，保持单一职责（设计编译器）便于后续 sync 上游更新；五阶段的其他能力做成同级独立脚本，每个职责清晰，组合即可。

2. **为什么 `multi_direction.py` 默认是 dry-run，要显式 `--generate` 才出图？**  
   默认 dry-run 防止用户误花钱；prompt 对比本身就有价值（看模型怎么把同一个 brief 拆成三种推理）。

3. **为什么 `verify_image.py` 用 doubao-vision 而不是其他 VLM？**  
   不引入新的 API key 配置，复用现有 `ARK_API_KEY`；doubao-vision-pro 对中文设计语境的判断比 GPT-4V / Claude Vision 更贴。已知偏倚（同公司模型评同公司模型可能偏宽松）写在 README 的 Notes 里。

4. **为什么用 junction 链接到 IDE skills 目录而不是复制？**  
   单一真实源，主项目改一处两边自动同步；删除 junction 不会删除主项目，安全。

5. **为什么把 `references/claude-design-sys-prompt-full.txt` 73KB 完整保留？**  
   这是 Claude Design 系统提示词的完整版（来源 [CL4R1T4S](https://github.com/elder-plinius/CL4R1T4S)）。摘要会丢失上下文细节，丢失就是丢失整个项目的设计判断能力，得不偿失。Token 成本不是核心瓶颈。

---

## [0.1.0] — 2026 上游初始版本

继承自 [@kangarooking/design-image-studio](https://github.com/kangarooking/design-image-studio) 的核心实现：

- 完整保留 Claude 设计系统提示词作为上游设计脑
- `design_image.py` 设计编译器：brief → design_reasoning → compiled_brief → final prompt
- `generate.py` 火山方舟 Seedream 调用封装：模型路由、重试、成本估算、模型 fallback
- 5 个任务类型（poster / product / ppt / infographic / teaching）
- 3 个方向偏置（conservative / balanced / bold）
- 3 个质量档（draft / final / premium）
- 14 个 references/*.md 任务文档

---

## 上游链接

- 上游 fork 来源：[kangarooking/design-image-studio](https://github.com/kangarooking/design-image-studio)（袋鼠帝）
- 设计系统提示词镜像：[CL4R1T4S/Claude-Design-Sys-Prompt.txt](https://github.com/elder-plinius/CL4R1T4S/blob/main/ANTHROPIC/Claude-Design-Sys-Prompt.txt)
- 工程方法论参考：[obra/superpowers](https://github.com/obra/superpowers)（Jesse Vincent）
