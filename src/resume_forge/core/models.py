"""
数据模型
========

使用 Pydantic v2 定义贯穿全流程的类型安全数据结构。
所有模块基于这些模型进行数据交换，保证一致性与可校验性。

模型图谱
--------
Resume            原始简历（结构化）
JobDescription    职位描述（结构化）
Competency        胜任力模型（从 JD 抽取）
TailoredResume    定制后的简历（含优化痕迹）
MatchReport       匹配度报告（量化分析）
OptimizationResult 单次优化的完整结果
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


# ============================================================
#  基础子模型
# ============================================================

class ContactInfo(BaseModel):
    """联系方式。"""

    model_config = ConfigDict(extra="allow")

    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    website: str = ""
    linkedin: str = ""
    github: str = ""


class Experience(BaseModel):
    """工作经历。"""

    company: str = ""
    title: str = ""
    start_date: str = ""
    end_date: str = ""
    location: str = ""
    bullets: list[str] = Field(default_factory=list, description="职责与成就，逐条")


class Education(BaseModel):
    """教育背景。"""

    school: str = ""
    degree: str = ""
    major: str = ""
    start_date: str = ""
    end_date: str = ""
    gpa: Optional[str] = None
    honors: list[str] = Field(default_factory=list)


class Project(BaseModel):
    """项目经历。"""

    name: str = ""
    role: str = ""
    description: str = ""
    tech_stack: list[str] = Field(default_factory=list)
    bullets: list[str] = Field(default_factory=list)


class SkillGroup(BaseModel):
    """技能分组。"""

    category: str = ""
    items: list[str] = Field(default_factory=list)


# ============================================================
#  简历与职位描述
# ============================================================

class Resume(BaseModel):
    """结构化简历。"""

    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = Field(default="", description="个人简介 / 求职意向")
    experiences: list[Experience] = Field(default_factory=list)
    educations: list[Education] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    skills: list[SkillGroup] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    raw_text: str = Field(default="", description="原始全文，兜底使用")

    def all_skill_items(self) -> list[str]:
        """扁平化所有技能条目。"""
        return [s for group in self.skills for s in group.items]

    def all_bullets(self) -> list[str]:
        """所有经历与项目的要点，用于语义匹配。"""
        bullets: list[str] = []
        for exp in self.experiences:
            bullets.extend(exp.bullets)
        for proj in self.projects:
            bullets.extend(proj.bullets)
        return bullets


class JobRequirement(BaseModel):
    """单条岗位要求。"""

    model_config = ConfigDict(extra="allow")

    text: str
    category: str = Field(default="general", description="硬技能/软技能/经验/学历等")
    must_have: bool = Field(default=True, description="是否硬性要求")
    matched: bool = Field(default=False, description="简历是否已覆盖")
    match_evidence: str = Field(default="", description="匹配证据")


class JobDescription(BaseModel):
    """结构化职位描述。"""

    title: str = ""
    company: str = ""
    department: str = ""
    location: str = ""
    summary: str = ""
    responsibilities: list[str] = Field(default_factory=list)
    requirements: list[JobRequirement] = Field(default_factory=list)
    nice_to_haves: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list, description="核心关键词（ATS 关键）")
    raw_text: str = ""

    def must_have_requirements(self) -> list[JobRequirement]:
        return [r for r in self.requirements if r.must_have]


# ============================================================
#  胜任力模型
# ============================================================

class CompetencyLevel(str, Enum):
    """胜任力等级。"""

    NOVICE = "novice"          # 入门
    INTERMEDIATE = "intermediate"  # 中级
    ADVANCED = "advanced"      # 高级
    EXPERT = "expert"          # 专家


class Competency(BaseModel):
    """胜任力：从 JD 抽取的能力维度。"""

    name: str
    category: str = Field(default="technical", description="technical/soft/domain")
    required_level: CompetencyLevel = CompetencyLevel.INTERMEDIATE
    importance: float = Field(default=0.5, ge=0.0, le=1.0, description="权重 0-1")
    evidence_in_resume: str = Field(default="", description="简历中的对应证据")
    gap: bool = Field(default=False, description="是否存在能力缺口")


class CompetencyModel(BaseModel):
    """岗位胜任力模型：JD 的能力维度全景。"""

    job_title: str = ""
    competencies: list[Competency] = Field(default_factory=list)

    def gaps(self) -> list[Competency]:
        """返回存在缺口的能力。"""
        return [c for c in self.competencies if c.gap]

    def total_weight(self) -> float:
        return sum(c.importance for c in self.competencies)


# ============================================================
#  匹配报告
# ============================================================

class ScoreBreakdown(BaseModel):
    """匹配度细分评分。"""

    semantic: float = Field(default=0.0, ge=0.0, le=100.0, description="语义相似度")
    keyword: float = Field(default=0.0, ge=0.0, le=100.0, description="关键词覆盖")
    competency: float = Field(default=0.0, ge=0.0, le=100.0, description="胜任力覆盖")
    ats: float = Field(default=0.0, ge=0.0, le=100.0, description="ATS 合规分")
    structure: float = Field(default=0.0, ge=0.0, le=100.0, description="结构完整性")


class MatchReport(BaseModel):
    """匹配度报告。"""

    overall_score: float = Field(default=0.0, ge=0.0, le=100.0)
    breakdown: ScoreBreakdown = Field(default_factory=ScoreBreakdown)
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    covered_requirements: list[str] = Field(default_factory=list)
    uncovered_requirements: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list, description="改进建议")

    @property
    def grade(self) -> str:
        """将分数转为等级。"""
        s = self.overall_score
        if s >= 90:
            return "A+"
        if s >= 80:
            return "A"
        if s >= 70:
            return "B"
        if s >= 60:
            return "C"
        return "D"


# ============================================================
#  定制简历与优化结果
# ============================================================

class OptimizationStep(BaseModel):
    """单轮 Agentic 优化的记录。"""

    iteration: int
    action: str = Field(description="本轮做了什么优化")
    score_before: float = 0.0
    score_after: float = 0.0
    rationale: str = ""


class TailoredResume(BaseModel):
    """定制后的简历。"""

    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = ""
    experiences: list[Experience] = Field(default_factory=list)
    educations: list[Education] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    skills: list[SkillGroup] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    target_job_title: str = ""
    optimization_steps: list[OptimizationStep] = Field(default_factory=list)


class OptimizationResult(BaseModel):
    """一次完整优化的最终产物。"""

    tailored_resume: TailoredResume
    match_report_before: MatchReport
    match_report_after: MatchReport
    competency_model: CompetencyModel
    job_description: JobDescription
    original_resume: Resume
    iterations: int = 0
    improvement: float = Field(default=0.0, description="匹配度提升幅度")

    @property
    def final_score(self) -> float:
        return self.match_report_after.overall_score

    @property
    def grade_improved(self) -> bool:
        return self.match_report_after.overall_score > self.match_report_before.overall_score
