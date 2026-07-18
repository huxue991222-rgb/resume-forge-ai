<div align="center">

# 🌸 ResumeForge AI

### 智能简历定制引擎 · Agentic Resume Optimization

**用 AI 重新定义简历定制 — 让每一份简历都为岗位而生**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-22A957?style=flat-square)](LICENSE)
[![Code Style](https://img.shields.io/badge/Code%20Style-Ruff-261230?style=flat-square)](https://docs.astral.sh/ruff/)
[![LLM](https://img.shields.io/badge/LLM-OpenAI%20Compatible-412991?style=flat-square&logo=openai&logoColor=white)](https://platform.openai.com/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-FF7B54?style=flat-square)](CONTRIBUTING.md)

</div>

---

## ✨ 项目简介

**ResumeForge AI** 是一个基于大语言模型（LLM）的智能简历定制引擎。它不是简单的"简历模板填空器"，而是一个 **Agentic 多轮优化系统** —— 模拟资深猎头反复打磨简历的完整工作流。

输入你的简历（Word）+ 目标岗位描述，引擎会：

1. 📄 **结构化解析** 简历与职位描述
2. 🎯 **胜任力建模** 从 JD 提炼能力维度
3. 📊 **多维匹配评分** 语义 + 关键词 + 胜任力 + ATS 合规
4. 🤖 **Agentic 多轮优化** 诊断缺口 → LLM 重写 → 评分择优 → 自我审视
5. 📝 **生成精美 Word 简历** 多主题、ATS 友好
6. 📈 **输出匹配度报告** 全程可解释

> **核心理念**：真实第一，匹配至上。绝不编造经历，只重新组织与强调已有信息。

---

## 🚀 核心亮点

| 亮点 | 说明 |
|------|------|
| 🤖 **Agentic 多轮优化** | 模拟猎头工作流：诊断 → 重写 → 评分 → 自我审视，循环直至达标 |
| 🎯 **胜任力建模** | 从 JD 提炼结构化能力维度，量化能力缺口 |
| 🧠 **语义匹配** | LLM Embedding + TF-IDF 双引擎计算语义相似度（自动降级） |
| 📊 **多维评分体系** | 语义×0.25 + 关键词×0.25 + 胜任力×0.25 + ATS×0.15 + 结构×0.10 |
| ✅ **ATS 合规引擎** | 关键词密度、结构完整性、成果量化度、篇幅合规性 |
| 🎨 **多主题排版** | Professional / Elegant / Modern 三套高端简历主题 |
| 🔌 **多 LLM 支持** | OpenAI / DeepSeek / 通义千问，一键切换 |
| 📈 **全程可解释** | 保留每轮优化动作、分数变化与决策依据 |

---

## 🏗️ 系统架构

```mermaid
graph TD
    A[📄 Word 简历] --> P1[ResumeParser]
    B[📋 JD 文本] --> P2[JDParser]
    P1 --> R[结构化 Resume]
    P2 --> J[结构化 JobDescription]
    J --> C[CompetencyBuilder<br/>胜任力建模]

    R --> M1{Matcher<br/>基线评分}
    C --> M1
    J --> M1

    M1 -->|MatchReport| AGENT[🤖 OptimizationAgent]

    subgraph AGENT [Agentic 优化循环]
        direction TB
        D[🔍 缺口诊断] --> G[✍️ 候选生成]
        G --> S[📊 评分择优]
        S --> Q{达标?}
        Q -->|否| CR[🧐 自我审视]
        CR -->|继续| D
        Q -->|是| END[✅ 停止]
        CR -->|无需继续| END
    end

    AGENT --> T[TailoredResume]
    T --> M2{Matcher<br/>终评}
    M2 --> OUT[📝 Word 简历 + 📈 匹配报告]
```

<details>
<summary>📖 查看完整数据流</summary>

```
输入层    解析层        建模层         评分层            优化层            输出层
───────  ────────     ────────      ────────         ────────         ────────
.docx →  ResumeParser → Resume  ─┐
                          ↓       ├→ ResumeMatcher → MatchReport ─→ OptimizationAgent → TailoredResume → ResumeBuilder → .docx
.txt  →  JDParser    → JD      ─┤        ↑                                              ↓
                          ↓       │        │                                          ReportRenderer → .md
                    CompetencyBuilder ─────┘
```

</details>

---

## 📦 安装教程

### 环境要求

- **Python ≥ 3.10**
- 一个 LLM API Key（任选其一）：
  - [DeepSeek](https://platform.deepseek.com/)（推荐，性价比高）
  - [OpenAI](https://platform.openai.com/)
  - [通义千问](https://dashscope.console.aliyun.com/)

### 方式一：pip 安装（推荐）

```bash
# 1. 克隆仓库
git clone https://github.com/yourname/resume-forge-ai.git
cd resume-forge-ai

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate        # Linux/macOS
# venv\Scripts\activate         # Windows

# 3. 安装依赖
pip install -r requirements.txt
pip install -e .

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env，填入你的 API Key
```

### 方式二：使用 Make（便捷）

```bash
make install    # 安装生产依赖
make dev        # 安装开发依赖（含测试工具）
```

### 环境变量配置

编辑 `.env` 文件：

```bash
# 服务商: openai | deepseek | qwen | custom
LLM_PROVIDER=deepseek

# 你的 API Key
LLM_API_KEY=sk-your-api-key-here

# Base URL（OpenAI 官方可留空）
LLM_BASE_URL=https://api.deepseek.com/v1

# 模型名称
LLM_MODEL=deepseek-chat

# Agentic 优化参数
AGENT_MAX_ITERATIONS=3
AGENT_TARGET_SCORE=85
```

<details>
<summary>🔧 各服务商配置速查</summary>

| 服务商 | LLM_PROVIDER | LLM_BASE_URL | LLM_MODEL |
|--------|--------------|--------------|-----------|
| DeepSeek | `deepseek` | `https://api.deepseek.com/v1` | `deepseek-chat` |
| OpenAI | `openai` | （留空） | `gpt-4o-mini` |
| 通义千问 | `qwen` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |

</details>

---

## 🎯 快速开始

### 命令行使用

```bash
# 一键定制简历
resume-forge tailor \
  --resume my_resume.docx \
  --jd job_description.txt \
  --output tailored_resume.docx

# 仅评分（不修改简历）
resume-forge score --resume my_resume.docx --jd job_description.txt

# 仅解析简历为 JSON
resume-forge parse --resume my_resume.docx
```

### 代码调用

```python
from resume_forge import ResumeForge

# 初始化引擎
forge = ResumeForge()

# 一键定制
result = forge.tailor(
    resume_path="my_resume.docx",
    jd_text=open("job_description.txt").read(),
)

# 查看结果
print(f"匹配度: {result.match_report_before.overall_score:.1f} "
      f"→ {result.match_report_after.overall_score:.1f}")
print(f"等级: {result.match_report_after.grade}")

# 导出匹配报告
forge.save_report(result, "match_report.md")
```

> 📌 更多用法见 [examples/](examples/) 目录与 [使用文档](docs/usage.md)。

---

## 📁 项目结构

```
resume-forge-ai/
├── 📄 README.md                  # 项目说明（本文件）
├── 📄 LICENSE
├── 📄 pyproject.toml             # Python 项目配置
├── 📄 requirements.txt           # 依赖清单
├── 📄 .env.example               # 环境变量模板
├── 📄 Makefile                   # 便捷命令
│
├── 📂 src/resume_forge/          # 源代码
│   ├── __init__.py
│   ├── cli.py                    # 命令行入口
│   ├── core/                     # 核心
│   │   ├── config.py             #   配置管理
│   │   ├── models.py             #   Pydantic 数据模型
│   │   └── pipeline.py           #   主流程编排
│   ├── parsers/                  # 解析器
│   │   ├── resume_parser.py      #   简历解析（Word）
│   │   └── jd_parser.py          #   职位描述解析
│   ├── ai/                       # AI 引擎
│   │   ├── provider.py           #   LLM 封装（多服务商）
│   │   ├── prompts.py            #   Prompt 工程
│   │   └── agent.py              #   Agentic 优化引擎
│   ├── analysis/                 # 分析引擎
│   │   ├── keywords.py           #   关键词提取
│   │   ├── embedding.py          #   语义嵌入
│   │   ├── ats_scorer.py         #   ATS 合规评分
│   │   └── matcher.py            #   综合匹配度
│   ├── generator/                # 生成器
│   │   ├── templates.py          #   主题与样式
│   │   └── resume_builder.py     #   Word 生成 + 报告
│   └── utils/                    # 工具
│       ├── logger.py
│       └── io.py
│
├── 📂 examples/                  # 示例代码
│   ├── basic_usage.py
│   └── advanced_usage.py
│
├── 📂 tests/                     # 单元测试
│   ├── test_parsers.py
│   ├── test_matcher.py
│   └── data/sample_jd.txt
│
└── 📂 docs/                      # 文档
    ├── architecture.md
    └── usage.md
```

---

## 🧠 技术深度

### Agentic 优化引擎

传统"一次生成"的简历优化容易遗漏细节。ResumeForge 采用 **多轮自我审视** 策略：

```
┌──────── 第 N 轮 ────────┐
│ 1. 缺口诊断              │  对比胜任力模型，找出未覆盖的能力
│ 2. 候选生成              │  LLM 基于诊断结果重写简历
│ 3. 评分择优              │  多维评分函数选出最优版本
│ 4. 自我审视              │  LLM 扮演审核官，决定是否继续
│ 5. 提前停止              │  达到目标分或审核官认可即终止
└─────────────────────────┘
```

每轮优化的动作、分数变化、决策依据都会被完整记录，输出到匹配报告中。

### 多维匹配评分

| 维度 | 权重 | 计算方式 |
|------|------|----------|
| 语义相似度 | 25% | LLM Embedding 余弦相似度（TF-IDF 降级） |
| 关键词覆盖 | 25% | JD 核心关键词在简历中的命中率 |
| 胜任力覆盖 | 25% | 能力缺口加权统计（核心能力权重高） |
| ATS 合规 | 15% | 关键词密度 + 结构 + 量化 + 篇幅 + 联系方式 |
| 结构完整性 | 10% | 必要板块齐全度 |

### ATS 合规引擎

模拟企业 ATS（申请人追踪系统）的筛选规则：

- **关键词密度**：核心关键词是否自然出现（非堆砌）
- **成果量化**：经历要点中数字/百分比/规模的比例
- **结构完整**：联系方式、简介、经历、教育、技能是否齐全
- **篇幅合规**：要点长度是否在 15-120 字符的黄金区间

---

## 🎨 简历主题

内置三套高端排版主题：

| 主题 | 风格 | 主色 | 适用场景 |
|------|------|------|----------|
| `professional` | 专业商务 | 深蓝 `#1F3A5F` | 通用、互联网、金融 |
| `elegant` | 优雅沉稳 | 近黑 `#2D2D2D` | 高管、咨询、传统行业 |
| `modern` | 现代活力 | 青蓝 `#0F4C5C` | 创意、设计、新锐公司 |

```python
from resume_forge.generator.resume_builder import ResumeBuilder

builder = ResumeBuilder(theme="modern")
builder.build(tailored_resume, "output/resume.docx")
```

---

## 📊 匹配度报告示例

引擎会生成一份详细的 Markdown 报告，包含：

- 优化前后的多维分数对比
- Agentic 每轮优化轨迹
- 胜任力模型与覆盖情况
- 关键词匹配分析（已匹配 / 缺失）
- 针对性改进建议

---

## 🛠️ 开发

```bash
# 运行测试
make test

# 代码检查
make lint

# 格式化
make format

# 清理
make clean
```

详见 [贡献指南](CONTRIBUTING.md)。

---

## 📜 License

[MIT License](LICENSE) — 自由使用、修改、分发。

---

## 🙏 致谢

本项目站在巨人的肩膀上：

- [python-docx](https://python-docx.readthedocs.io/) — Word 文档处理
- [Pydantic](https://docs.pydantic.dev/) — 数据建模与校验
- [OpenAI Python SDK](https://github.com/openai/openai-python) — LLM 接口
- [Rich](https://rich.readthedocs.io/) — 终端美化
- [jieba](https://github.com/fxsjy/jieba) — 中文分词
- [scikit-learn](https://scikit-learn.org/) — TF-IDF 与相似度计算

---

<div align="center">

**如果这个项目对你有帮助，欢迎 ⭐ Star 支持！**

Made with 🌸 by ResumeForge AI

</div>
