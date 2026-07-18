# 🏗️ 架构设计

> ResumeForge AI 的系统架构与设计哲学

---

## 一、设计目标

| 目标 | 实现方式 |
|------|----------|
| **精准匹配** | 多维评分 + 胜任力建模，量化简历与岗位的契合度 |
| **真实可靠** | Prompt 铁律约束"绝不编造"，只重组强调已有信息 |
| **可解释** | 保留 Agentic 每轮动作、分数变化、决策依据 |
| **可扩展** | 模块化解耦，LLM Provider 可替换，主题可扩展 |
| **健壮性** | LLM 失败自动降级（Embedding→TF-IDF，分析→本地兜底） |

---

## 二、分层架构

```
┌─────────────────────────────────────────────────────┐
│                    CLI / API 层                       │
│              cli.py · ResumeForge 入口                │
├─────────────────────────────────────────────────────┤
│                    编排层 (Pipeline)                  │
│                   pipeline.py                         │
│        串联 解析→建模→评分→优化→生成 全流程            │
├──────────┬──────────┬───────────┬───────────────────┤
│  解析层   │  AI 层    │  分析层    │    生成层          │
│ parsers/ │   ai/     │ analysis/ │  generator/       │
│          │          │           │                   │
│ Resume   │ Provider │ Keywords  │ ResumeBuilder     │
│ Parser   │ Prompts  │ Embedding │ Templates         │
│ JDParser │ Agent    │ ATSScorer │ ReportRenderer    │
│          │          │ Matcher   │                   │
├──────────┴──────────┴───────────┴───────────────────┤
│                    数据模型层 (Models)                │
│             core/models.py (Pydantic v2)             │
├─────────────────────────────────────────────────────┤
│                    基础设施层                         │
│          config.py · utils/ · logger · io            │
└─────────────────────────────────────────────────────┘
```

---

## 三、核心数据流

```
.docx ─→ ResumeParser ─→ Resume ─────────────────────┐
                                                       ├─→ ResumeMatcher ─→ MatchReport(基线)
.txt  ─→ JDParser    ─→ JobDescription ─→ CompetencyBuilder ─→ CompetencyModel ─┘
                                              │
                                              ↓
                                    OptimizationAgent (循环)
                                    ├─ 缺口诊断 (diagnose_gaps)
                                    ├─ 候选生成 (LLM 重写)
                                    ├─ 评分择优 (Matcher)
                                    └─ 自我审视 (self_critique)
                                              │
                                              ↓
                                       TailoredResume
                                              │
                              ┌───────────────┴───────────────┐
                              ↓                               ↓
                      ResumeMatcher                     ReportRenderer
                      (终评 MatchReport)                  (Markdown 报告)
                              │
                              ↓
                      ResumeBuilder ─→ .docx
```

---

## 四、Agentic 优化引擎详解

### 4.1 为什么需要多轮？

单次 LLM 重写存在局限：
- 可能遗漏部分缺口
- 措辞优化不够深入
- 无法自我检验效果

多轮优化模拟人类专家的"写→审→改"循环，逐步逼近最优。

### 4.2 循环逻辑

```python
for i in range(1, max_iterations + 1):
    # 1. 诊断缺口：对比胜任力模型，找出未覆盖能力
    competency = diagnose_gaps(current, competency)

    # 2. 候选生成：LLM 基于缺口重写简历
    candidates = generate_candidates(current, jd, competency, score)

    # 3. 评分择优：对每个候评分，选最优
    best, best_score = select_best(candidates, jd, competency)

    # 4. 记录本轮
    steps.append(OptimizationStep(...))

    # 5. 提前停止判断
    if best_score >= target_score:
        break

    # 6. 自我审视：LLM 决定是否继续
    critique = self_critique(best, jd, score)
    if not critique.should_continue:
        break
```

### 4.3 评分函数

```
总分 = 语义 × 0.25 + 关键词 × 0.25 + 胜任力 × 0.25 + ATS × 0.15 + 结构 × 0.10
```

权重设计逻辑：
- **语义 + 关键词 + 胜任力**各占 25%，三者共同决定"内容匹配度"
- **ATS** 占 15%，保证机器可读性
- **结构** 占 10%，保证信息完整度

---

## 五、LLM Provider 设计

采用 **OpenAI 兼容协议**，一套代码支持多服务商：

```
LLMProvider
├── chat()        普通对话
├── chat_json()   结构化对话（强制 JSON + Pydantic 校验）
└── embed()       文本向量化
```

`chat_json` 是核心：通过 schema 提示 + JSON 提取 + Pydantic 校验 + tenacity 重试，保证结构化输出的可靠性。

---

## 六、降级策略

为保证健壮性，关键路径均有降级方案：

| 模块 | 首选方案 | 降级方案 |
|------|----------|----------|
| 语义相似度 | LLM Embedding | TF-IDF 余弦相似度 |
| 关键词提取 | LLM 解析 | jieba + TF-IDF 本地提取 |
| 匹配分析 | LLM 细致分析 | 本地规则兜底 |
| JSON 解析 | 直接解析 | 正则提取 + 容错 |

---

## 七、扩展点

### 添加新 LLM 服务商

只需在 `config.py` 的 `_DEFAULT_BASE_URLS` 与 `_DEFAULT_MODELS` 中添加映射，无需改动业务代码。

### 添加新简历主题

在 `generator/templates.py` 中定义新的 `ColorScheme + Typography + Layout`，注册到 `THEMES` 字典即可。

### 添加新评分维度

1. 在 `core/models.py` 的 `ScoreBreakdown` 中添加字段
2. 在 `analysis/matcher.py` 中实现计算逻辑
3. 调整 `_weighted_total` 的权重
