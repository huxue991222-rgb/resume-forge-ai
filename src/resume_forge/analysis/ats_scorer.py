"""
ATS 合规性评分
==============

ATS (Applicant Tracking System) 是企业筛选简历的自动化系统。
本模块模拟 ATS 的检查规则，对简历进行合规性评分：

检查项：
1. 关键词密度：核心关键词是否充分出现（非堆砌）
2. 结构完整性：必要板块是否齐全（联系方式/简介/经历/教育/技能）
3. 可量化程度：经历要点中数字/成果的比例
4. 篇幅合规：要点长度适中，不过长不过短
5. 联系方式完整：邮箱、电话是否齐全
"""

from __future__ import annotations

import re
import string

from resume_forge.core.models import (
    Resume,
    TailoredResume,
    JobDescription,
    ScoreBreakdown,
)

# 数字 / 量化指标正则
_NUM_PATTERN = re.compile(r"\d+%|\d+\.\d+|¥[\d,.]+|\$[\d,.]+|\d{2,}")
# 动词开头（英文）
_ACTION_VERBS = {
    "led", "built", "designed", "developed", "implemented", "created",
    "optimized", "improved", "launched", "managed", "drove", "delivered",
    "achieved", "reduced", "increased", "automated", "architected",
    "主导", "设计", "开发", "实现", "优化", "搭建", "负责", "推动",
    "落地", "构建", "完成", "提升", "降低", "自动化", "重构",
}


class ATSScorer:
    """ATS 合规性评分器。"""

    def score(
        self,
        resume: Resume | TailoredResume,
        jd: JobDescription,
    ) -> float:
        """返回 ATS 合规分（0-100）。"""
        scores = self.score_detail(resume, jd)
        # 加权平均
        return round(
            scores["keyword_density"] * 0.35
            + scores["structure"] * 0.25
            + scores["quantification"] * 0.20
            + scores["length"] * 0.10
            + scores["contact"] * 0.10,
            1,
        )

    def score_detail(
        self, resume: Resume | TailoredResume, jd: JobDescription
    ) -> dict[str, float]:
        """返回各项 ATS 检查的细分分数。"""
        full_text = self._full_text(resume).lower()
        return {
            "keyword_density": self._keyword_density(full_text, jd.keywords),
            "structure": self._structure_score(resume),
            "quantification": self._quantification_score(resume),
            "length": self._length_score(resume),
            "contact": self._contact_score(resume),
        }

    # ----------------------------------------------------------
    @staticmethod
    def _full_text(resume: Resume | TailoredResume) -> str:
        parts = [resume.summary]
        parts.extend(resume.all_bullets())
        for sg in resume.skills:
            parts.append(" ".join(sg.items))
        for p in resume.projects:
            parts.append(p.description)
        return "\n".join(parts)

    @staticmethod
    def _keyword_density(text: str, keywords: list[str]) -> float:
        """关键词覆盖度。"""
        if not keywords:
            return 80.0
        hit = sum(1 for kw in keywords if kw.lower() in text)
        ratio = hit / len(keywords)
        return round(ratio * 100, 1)

    @staticmethod
    def _structure_score(resume: Resume | TailoredResume) -> float:
        """结构完整性。"""
        checks = [
            bool(resume.contact.name),
            bool(resume.contact.email or resume.contact.phone),
            bool(resume.summary),
            len(resume.experiences) > 0,
            len(resume.educations) > 0,
            len(resume.skills) > 0,
        ]
        return round(sum(checks) / len(checks) * 100, 1)

    @staticmethod
    def _quantification_score(resume: Resume | TailoredResume) -> float:
        """经历要点的量化程度。"""
        bullets = resume.all_bullets()
        if not bullets:
            return 0.0
        quantified = sum(1 for b in bullets if _NUM_PATTERN.search(b))
        return round(quantified / len(bullets) * 100, 1)

    @staticmethod
    def _length_score(resume: Resume | TailoredResume) -> float:
        """要点长度合规（15-120 字符为佳）。"""
        bullets = resume.all_bullets()
        if not bullets:
            return 0.0
        good = sum(1 for b in bullets if 15 <= len(b) <= 120)
        return round(good / len(bullets) * 100, 1)

    @staticmethod
    def _contact_score(resume: Resume | TailoredResume) -> float:
        """联系方式完整度。"""
        c = resume.contact
        fields = [c.email, c.phone, c.name]
        filled = sum(1 for f in fields if f)
        return round(filled / len(fields) * 100, 1)
