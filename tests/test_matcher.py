"""
匹配度引擎单元测试
==================

测试匹配度计算的纯逻辑部分（关键词覆盖、胜任力加权等）。
"""

from resume_forge.analysis.matcher import ResumeMatcher
from resume_forge.analysis.ats_scorer import ATSScorer
from resume_forge.core.models import (
    Resume,
    ContactInfo,
    Experience,
    SkillGroup,
    JobDescription,
    JobRequirement,
    CompetencyModel,
    Competency,
    CompetencyLevel,
    MatchReport,
    ScoreBreakdown,
)


class TestCompetencyModel:
    def test_gaps(self):
        model = CompetencyModel(
            competencies=[
                Competency(name="Python", importance=0.9, gap=False),
                Competency(name="K8s", importance=0.6, gap=True),
                Competency(name="沟通", importance=0.3, gap=False),
            ]
        )
        gaps = model.gaps()
        assert len(gaps) == 1
        assert gaps[0].name == "K8s"

    def test_total_weight(self):
        model = CompetencyModel(
            competencies=[
                Competency(name="A", importance=0.5),
                Competency(name="B", importance=0.3),
            ]
        )
        assert abs(model.total_weight() - 0.8) < 1e-6


class TestMatchReport:
    def test_grade(self):
        for score, expected in [
            (95, "A+"), (85, "A"), (75, "B"), (65, "C"), (50, "D")
        ]:
            report = MatchReport(overall_score=score)
            assert report.grade == expected


class TestResumeMatcherHelpers:
    def test_keyword_score(self):
        matcher = ResumeMatcher(llm=None)  # 仅测试纯逻辑
        resume = Resume(
            contact=ContactInfo(name="test"),
            skills=[SkillGroup(category="lang", items=["Python", "Docker"])],
            summary="熟悉 Python 和 Docker",
        )
        jd = JobDescription(keywords=["Python", "Docker", "K8s"])
        score, matched, missing = matcher._keyword_score(resume, jd)
        assert "Python" in matched or "python" in [m.lower() for m in matched]
        assert "K8s" in missing
        assert 0 < score < 100

    def test_competency_score(self):
        matcher = ResumeMatcher(llm=None)
        model = CompetencyModel(
            competencies=[
                Competency(name="A", importance=1.0, gap=False),
                Competency(name="B", importance=1.0, gap=True),
            ]
        )
        score = matcher._competency_score(model)
        assert abs(score - 50.0) < 1e-6
