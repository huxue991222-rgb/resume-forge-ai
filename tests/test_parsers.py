"""
解析器单元测试
==============

测试关键词提取与简历文本解析的纯逻辑部分（不依赖 LLM）。
LLM 相关测试需要 API Key，标记为集成测试。
"""

from resume_forge.analysis.keywords import KeywordExtractor
from resume_forge.analysis.ats_scorer import ATSScorer
from resume_forge.core.models import (
    Resume,
    ContactInfo,
    Experience,
    SkillGroup,
    JobDescription,
    JobRequirement,
)


class TestKeywordExtractor:
    def test_extract_chinese(self):
        text = "需要熟悉 Python 后端开发，具备数据库设计和分布式系统经验"
        kws = KeywordExtractor().extract(text, topk=10)
        assert len(kws) > 0
        # 至少能提取到部分关键词
        assert any("python" in k.lower() for k in kws)

    def test_extract_english(self):
        text = "Experience with Python, Docker, Kubernetes, and AWS is required."
        kws = KeywordExtractor().extract(text, topk=10)
        assert "python" in [k.lower() for k in kws]

    def test_extract_empty(self):
        assert KeywordExtractor().extract("", topk=10) == []


class TestATSScorer:
    def _make_resume(self) -> Resume:
        return Resume(
            contact=ContactInfo(name="张三", email="zhangsan@test.com", phone="13800000000"),
            summary="资深后端工程师",
            experiences=[
                Experience(
                    company="某公司",
                    title="后端工程师",
                    bullets=["负责设计并优化 API，QPS 提升 200%", "降低了 30% 的延迟"],
                )
            ],
            skills=[SkillGroup(category="编程语言", items=["Python", "Go"])],
        )

    def _make_jd(self) -> JobDescription:
        return JobDescription(
            title="后端工程师",
            keywords=["Python", "API", "分布式", "Docker"],
            requirements=[JobRequirement(text="熟悉 Python", must_have=True)],
        )

    def test_score_returns_float(self):
        scorer = ATSScorer()
        score = scorer.score(self._make_resume(), self._make_jd())
        assert 0 <= score <= 100

    def test_structure_score(self):
        scorer = ATSScorer()
        detail = scorer.score_detail(self._make_resume(), self._make_jd())
        assert "structure" in detail
        assert detail["structure"] > 0

    def test_quantification_score(self):
        scorer = ATSScorer()
        detail = scorer.score_detail(self._make_resume(), self._make_jd())
        # 有数字的要点应被识别
        assert detail["quantification"] > 0
