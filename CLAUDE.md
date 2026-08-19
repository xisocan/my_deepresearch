# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

开源项目 [dzhng/deep-research](https://github.com/dzhng/deep-research)（TypeScript）的 Python 移植版，实现**深度检索/深度研究**功能：自动进行多轮、多层次的网络搜索和信息分析，最终生成结构化研究报告。

工具链：uv（uv_build 构建后端，src-layout，Python 3.12）。所有代码注释与日志均为**中文**，新增代码请保持中文注释风格。

## 常用命令

```bash
uv sync                       # 安装依赖（首次运行）
uv run deepresearch           # 运行交互式 CLI（深度研究入口）
uv run python -c "import deepresearch.run"   # 导入冒烟测试
uv run python -m deepresearch.chat_llm       # 单独运行某模块的 __main__ 示例
```

无测试框架、无 lint 配置。运行前需设置环境变量（缺 key 时程序会报错退出）：

```bash
export FIRECRAWL_KEY=...                          # Firecrawl 搜索 API
export DEEPSEEK_API_KEY=...                       # 可回退到 OPENAI_API_KEY
export DEEPSEEK_BASE_URL=https://api.deepseek.com # 默认值
export DEEPSEEK_MODEL=deepseek-chat               # 默认值
```

## 架构与数据流

```
run.py（交互式 CLI）
  ├─ generate_feedback()        ← feedback.py：就初始查询追问澄清问题
  └─ deep_research()            ← deep_research.py：核心递归研究循环
       ├─ generate_serp_queries()     用 AI 生成 breadth 个搜索查询
       ├─ firecrawl.search()          执行搜索（FirecrawlApp）
       ├─ process_serp_result()       提取学习成果 learnings + 后续问题
       └─ 递归调用自身（breadth/2, depth-1）直到 depth=0
  └─ write_final_report() / write_final_answer() → 保存 report.md / answer.md
```

### 模块职责

- [run.py](src/deepresearch/run.py) — 入口与编排。读取环境变量构造 `FirecrawlApp` + `AIClient`，校验 key，定义同步 `main()`（console script 入口 `deepresearch.run:main`）。**日志格式靠模块顶层的 `logging.basicConfig`，必须放在包内模块导入语句之前**（各模块导入时会调用 basicConfig，先调用者生效）。
- [deep_research.py](src/deepresearch/deep_research.py) — 核心引擎。`AIClient`（OpenAI 兼容接口，用 `response_format=json_object` + 手写 schema 描述生成结构化对象）、`FirecrawlApp`（requests 直连 Firecrawl API）、递归 `deep_research(query, breadth, depth, firecrawl, ai_client, system_prompt)`。返回 pydantic 模型 `ResearchResult`（**用 `result.learnings` 取字段，不是 dict 的 `.get()`**）。
- [feedback.py](src/deepresearch/feedback.py) — 澄清问题生成，`generate_feedback(query, ai_client, system_prompt_text)`。与 deep_research.py 各有一个 `AIClient`（签名一致，含 `base_url` 参数）。
- [prompts.py](src/deepresearch/prompts.py) — 系统提示词。深度研究用 `get_research_system_prompt()`，澄清问题用 `get_feedback_system_prompt()`。
- [chat_llm.py](src/deepresearch/chat_llm.py) — 独立的 DeepSeek 文本客户端 `visit_llm(prompt, ...)`，`get_client()` 懒加载（避免导入时缺 key 报错）。研究流程本身不用它。

### 关键约定（非显而易见）

- **递归参数衰减**：每层 `new_breadth = max(1, breadth // 2)`、`new_depth = depth - 1`，用信号量（`FIRECRAWL_CONCURRENCY`，默认 2）限制并发。
- **失败优雅降级**：搜索失败（`SearchResponse.success=False`、空 key、空内容）会提前跳过该查询并记录日志，不会中断整个流程；不会用空内容调用 AI（避免幻觉）。
- **DeepSeek JSON 模式**：`json_object` 响应格式要求提示词中包含 "json" 字样，修改/新增系统提示词时须保留。
- **占位兜底已移除**：run.py 不再有 mock 兜底，导入失败会直接抛错暴露。
- **API key 一律走环境变量**（chat_llm 的硬编码 key 已移除），`.env` 已被 .gitignore 忽略。
- [report.md](report.md) 是程序运行产物（会被覆盖），不是源文件。
