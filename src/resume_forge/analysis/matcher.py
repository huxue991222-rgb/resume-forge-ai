"""
综合匹配度引擎
==============

融合多维信号，量化简历与岗位的匹配程度：

    ┌─────────────────────────────────────────────┐
    │  语义相似度  (Embedding / TF-IDF)            │
    │  关键词覆盖  (ATS 关键词命中率)              │
    │  胜任力覆盖  (能力缺口加权统计)              │
    │  ATS 合规   (结构/量化/篇幅/联系)           │
    │  LLM 分析   (covered/uncovered/建议)        │
    └─────────────────────────────────────────────┘
                        ↓
              加权综合 → MatchReport

总分 = 语义×0.25 + 关键词×0.25 + 胜任力×0.25 + ATS×0.15 + 结构×0.10
"""

from __future__ import annotations

import json
import logging
from typing import Optional, Union

from pydantic import BaseModel, Field

from resume_forge.ai import prompts
from resume_forge.ai.provider import LLMProvider
from resume_forge.analysis.embedding import EmbeddingEngine
from resume_forge.analysis.ats_scorer import ATSScorer
from resume_forge.analysis.keywords import KeywordExtractor
from resume_forge.core.models import (
    Resume,
    TailoredResume,
    JobDescription,
    CompetencyModel,
    MatchReport,
    ScoreBreakdown,
)

logger = logging.getLogger(__name__)


class _LLMAnalysis(BaseModel):
    """LLM 辅助分析的返回结构。"""

    covered: list[str] = Field(default_factory=list)
    uncovered: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    competency_score: float = 0.0
    keyword_score: float = 0.0
    structure_score: float = 0.0


class ResumeMatcher:
    """多维匹配度计算引擎。"""

    def __init__(self, llm: LLMProvider) -> None:
        self.llm = llm
        self.embedding = EmbeddingEngine(llm)
        self.keyword_extractor = KeywordExtractor()

    def score(
        self,
        resume: Union[Resume, TailoredResume],
        jd: JobDescription,
        competency: CompetencyModel,
        ats_scorer: Optional[ATSScorer] = None,
    ) -> MatchReport:
        """计算完整的匹配度报告。"""
        ats_scorer = ats_scorer or ATSScorer()

        # 1. 语义相似度
        semantic = self._semantic_score(resume, jd)

        # 2. 关键词覆盖
        keyword_score, matched_kw, missing_kw = self._keyword_score(resume, jd)

        # 3. 胜任力覆盖（加权）
        comp_score = self._competency_score(competency)

        # 4. ATS 合规
        ats_score = ats_scorer.score(resume, jd)

        # 5. 结构完整性
        struct_score = ats_scorer.score_detail(resume, jd)["structure"]

        # 6. LLM 辅助分析（covered/uncovered/建议）
        analysis = self._llm_analysis(resume, jd, competency)

        # 综合加权
        breakdown = ScoreBreakdown(
            semantic=round(semantic * 100, 1),
            keyword=round(keyword_score, 1),
            competency=round(comp_score, 1),
            ats=round(ats_score, 1),
            structure=round(struct_score, 1),
        )
        overall = self._weighted_total(breakdown)

        return MatchReport(
            overall_score=round(overall, 1),
            breakdown=breakdown,
            matched_keywords=matched_kw,
            missing_keywords=missing_kw,
            covered_requirements=analysis.covered,
            uncovered_requirements=analysis.uncovered,
            suggestions=analysis.suggestions,
        )

    # ----------------------------------------------------------
    #  各维度评分
    # ----------------------------------------------------------
    def _semantic_score(self, resume: Resume | TailoredResume, jd: JobDescription) -> float:
        """语义相似度 0-1。"""
        resume_text = self._resume_to_text(resume)
        jd_text = self._jd_to_text(jd)
        return self.embedding.similarity(resume_text, jd_text)

    def _keyword_score(
        self, resume: Resume | TailoredResume, jd: JobDescription
    ) -> tuple[float, list[str], list[str]]:
        """关键词覆盖度。返回 (分数, 已匹配, 缺失)。"""
        resume_text = self._resume_to_text(resume).lower()
        keywords = jd.keywords or []
        if not keywords:
            return 80.0, [], []

        matched, missing = [], []
        for kw in keywords:
            if kw.lower() in resume_text:
                matched.append(kw)
            else:
                missing.append(kw)
        score = len(matched) / len(keywords) * 100 if keywords else 0
        return score, matched, missing

    @staticmethod
    def _competency_score(competency: CompetencyModel) -> float:
        """胜任力加权覆盖度。"""
        total_weight = competency.total_weight()
        if total_weight <= 0 or not competency.competencies:
            return 0.0
        covered_weight = sum(
            c.importance for c in competency.competencies if not c.gap
        )
        return covered_weight / total_weight * 100

    def _llm_analysis(
        self,
        resume: Resume | TailoredResume,
        jd: JobDescription,
        competency: CompetencyModel,
    ) -> _LLMAnalysis:
        """调用 LLM 做细致的覆盖分析。"""
        resume_json = json.dumps(
            resume.model_dump(), ensure_ascii=False, indent=2
        )
        jd_json = jd.model_dump_json(indent=2)
        keywords = ", ".join(jd.keywords)
        try:
            return self.llm.chat_json(
                system=prompts.MATCH_ANALYSIS_SYSTEM,
                user=prompts.MATCH_ANALYSIS_USER.format(
                    resume_json=resume_json,
                    jd_json=jd_json,
                    keywords=keywords,
                ),
                schema=_LLMAnalysis,
                temperature=0.2,
            )
        except Exception as e:  # noqa: BLE001
            logger.warning("LLM 匹配分析失败，使用本地兜底: %s", e)
            return self._local_analysis(resume, jd)

    @staticmethod
    def _local_analysis(
        resume: Resume | TailoredResume, jd: JobDescription
    ) -> _LLMAnalysis:
        """LLM 不可用时的本地兜底分析。"""
        resume_text = ResumeMatcher._resume_to_text(resume).lower()
        covered, uncovered = [], []
        for req in jd.must_have_requirements():
            (covered if req.text.lower()[:20] in resume_text else uncovered).append(
                req.text
            )
        suggestions = []
        if uncovered:
            suggestions.append("针对未覆盖的硬性要求补充相关经历或技能描述。")
        if not resume.summary:
            suggestions.append("添加一段针对该岗位定制的个人简介。")
        suggestions.append("确保经历要点使用 STAR 法则并量化成果。")
        return _LLMAnalysis(
            covered=covered,
            uncovered=uncovered,
            suggestions=suggestions,
            competency_score=0.0,
            keyword_score=0.0,
            structure_score=0.0,
        )

    # ----------------------------------------------------------
    @staticmethod
    def _weighted_total(b: ScoreBreakdown) -> float:
        return (
            b.semantic * 0.25
            + b.keyword * 0.25
            + b.competency * 0.25
            + b.ats * 0.15
            + b.structure * 0.10
        )

    @staticmethod
    def _resume_to_text(resume: Resume | TailoredResume) -> str:
        parts = [resume.summary]
        parts.extend(resume.all_bullets())
        for sg in resume.skills:
            parts.append(f"{sg.category}: {' '.join(sg.items)}")
        for p in resume.projects:
            parts.append(f"{p.name} {p.description}")
        return "\n".join(parts)

    @staticmethod
    def _jd_to_text(jd: JobDescription) -> str:
        parts = [jd.title, jd.summary]
        parts.extend(jd.responsibilities)
        parts.extend(r.text for r in jd.requirements)
        parts.extend(jd.nice_to_haves)
        parts.extend(jd.keywords)
        return "\n".join(parts)
