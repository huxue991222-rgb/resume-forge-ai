# 📖 使用指南

> ResumeForge AI 完整使用文档

---

## 一、安装

详见 [README.md · 安装教程](../README.md#-安装教程)。

---

## 二、命令行使用

### 2.1 一键定制（`tailor`）

最常用的命令，输入简历 + JD，输出优化后的简历与报告。

```bash
resume-forge tailor \
  --resume my_resume.docx \
  --jd job_description.txt \
  --output tailored_resume.docx \
  --theme professional \
  --iterations 3
```

**参数说明：**

| 参数 | 简写 | 说明 |
|------|------|------|
| `--resume` | `-r` | 简历文件路径（.docx / .txt） |
| `--jd` | `-j` | 职位描述文件路径（.txt） |
| `--jd-text` | | 直接传入 JD 文本（与 `--jd` 二选一） |
| `--output` | `-o` | 输出 Word 路径，默认 `output/tailored_resume.docx` |
| `--report` / `--no-report` | | 是否生成 Markdown 匹配报告 |
| `--theme` | `-t` | 简历主题：professional / elegant / modern |
| `--iterations` | | Agentic 最大迭代轮数（覆盖 .env 配置） |
| `--verbose` | `-v` | 详细日志 |

**从标准输入读取 JD：**

```bash
resume-forge tailor --resume my.docx
# 然后粘贴 JD 文本，按 Ctrl+D (Unix) / Ctrl+Z (Windows) 结束
```

### 2.2 仅评分（`score`）

不修改简历，只计算匹配度，适合评估现有简历。

```bash
resume-forge score --resume my.docx --jd job.txt
```

输出示例：

```
┌─ 📊 匹配度报告 ──────────────────────┐
│ 匹配度: 62.5 / 100 (C)               │
│ 语义 58 · 关键词 45 · 胜任力 70 · ATS 80 │
└──────────────────────────────────────┘

缺失关键词: K8s, Spark, Flink, GBDT
改进建议:
  1. 针对未覆盖的硬性要求补充相关经历...
  2. 添加一段针对该岗位定制的个人简介。
  3. 确保经历要点使用 STAR 法则并量化成果。
```

### 2.3 仅解析（`parse`）

将简历解析为结构化 JSON，便于二次开发。

```bash
resume-forge parse --resume my.docx
```

---

## 三、代码调用

### 3.1 基础用法

```python
from resume_forge import ResumeForge

forge = ResumeForge()
result = forge.tailor("my.docx", jd_text)

print(f"匹配度: {result.match_report_after.overall_score}")
```

### 3.2 分步调用

需要精细控制时，可分步调用各模块：

```python
from resume_forge import ResumeForge

forge = ResumeForge()

# 分步执行
resume = forge.parse_resume("my.docx")
jd = forge.parse_jd(jd_text)
competency = forge.build_competency_model(jd)
report = forge.score_match(resume, jd, competency)

print(f"基线匹配度: {report.overall_score}")
```

### 3.3 自定义配置

```python
from resume_forge import ResumeForge, Settings, LLMConfig, AgentConfig

settings = Settings(
    llm=LLMConfig(
        provider="openai",
        api_key="sk-xxx",
        model="gpt-4o",
    ),
    agent=AgentConfig(
        max_iterations=5,
        target_score=95,
    ),
)
forge = ResumeForge(settings=settings)
```

### 3.4 多主题生成

```python
from resume_forge.generator.resume_builder import ResumeBuilder

for theme in ["professional", "elegant", "modern"]:
    builder = ResumeBuilder(theme=theme)
    builder.build(result.tailored_resume, f"output/resume_{theme}.docx")
```

---

## 四、配置详解

所有配置通过 `.env` 文件或环境变量管理：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `LLM_PROVIDER` | `deepseek` | 服务商 |
| `LLM_API_KEY` | | API Key（必填） |
| `LLM_BASE_URL` | 按服务商 | 接口地址 |
| `LLM_MODEL` | 按服务商 | 模型名 |
| `LLM_TEMPERATURE` | `0.7` | 生成温度 |
| `LLM_MAX_TOKENS` | `4096` | 最大 token |
| `AGENT_MAX_ITERATIONS` | `3` | Agentic 最大轮数 |
| `AGENT_TARGET_SCORE` | `85` | 目标匹配度（达标即停） |
| `OUTPUT_DIR` | `./output` | 输出目录 |
| `LOG_LEVEL` | `INFO` | 日志级别 |

---

## 五、输出说明

### 5.1 Word 简历

生成的 `.docx` 包含：
- 姓名 + 求职意向 + 联系方式（居中头部）
- 个人简介（针对岗位定制）
- 工作经历（STAR 法则、量化成果、日期右对齐）
- 项目经历（技术栈标注）
- 专业技能（分组、JD 关键词对齐）
- 教育背景
- 证书与语言能力

### 5.2 匹配报告

生成的 `.md` 报告包含：
- 优化前后多维分数对比表
- Agentic 每轮优化轨迹
- 胜任力模型与覆盖情况
- 关键词匹配分析
- 改进建议清单

---

## 六、常见问题

<details>
<summary><b>API Key 报错？</b></summary>

检查 `.env` 文件是否存在且 `LLM_API_KEY` 已正确填写。确认 `LLM_BASE_URL` 与服务商匹配。
</details>

<details>
<summary><b>Word 简历解析不完整？</b></summary>

确保文件为 `.docx` 格式（非 `.doc`）。如简历用复杂表格排版，可先转为纯文本测试。
</details>

<details>
<summary><b>优化效果不明显？</b></summary>

- 增大 `AGENT_MAX_ITERATIONS`（如 4-5）
- 提高 `AGENT_TARGET_SCORE`（如 90）
- 检查简历内容是否过于简略（建议每条经历 3-5 个要点）
</details>

<details>
<summary><b>Embedding 报错？</b></summary>

部分服务商（如 DeepSeek）暂不支持 Embedding，引擎会自动降级为 TF-IDF，不影响使用。
</details>
