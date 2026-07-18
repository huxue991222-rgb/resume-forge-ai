"""
ResumeForge AI — 智能简历定制引擎
==================================

用 AI 重新定义简历定制：输入你的简历 + 目标岗位描述，
输出一份针对性优化、ATS 友好的全新简历。

核心能力
--------
- 结构化解析 Word 简历与职位描述
- LLM 驱动的胜任力建模与简历重写
- Agentic 多轮自我审视优化
- 语义嵌入匹配度量化
- ATS 合规性评分与关键词优化
- 多版本生成择优

快速开始
--------
>>> from resume_forge import ResumeForge
>>> forge = ResumeForge()
>>> result = forge.tailor("my_resume.docx", "job_description.txt")
>>> result.save("tailored_resume.docx")
"""

from resume_forge.core.config import Settings, load_settings
from resume_forge.core.models import (
    Resume,
    JobDescription,
    Competency,
    TailoredResume,
    MatchReport,
    OptimizationResult,
)
from resume_forge.core.pipeline import ResumeForge

__version__ = "1.0.0"
__all__ = [
    "ResumeForge",
    "Settings",
    "load_settings",
    "Resume",
    "JobDescription",
    "Competency",
    "TailoredResume",
    "MatchReport",
    "OptimizationResult",
    "__version__",
]
