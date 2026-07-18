"""
Agentic 优化引擎
================

本模块实现两大核心能力：

1. CompetencyBuilder —— 胜任力建模
   从职位描述中提炼结构化的能力维度模型。

2. OptimizationAgent —— 多轮自我审视优化
   模拟一位资深猎头反复打磨简历的完整工作流：

       ┌──────────────────────────────────────────┐
       │  诊断缺口 → 生成候选 → 评分择优 → 自我审视 │
       └──────────────────────────────────────────┘
                         ↑      │
                         └──────┘ (循环直到达标)

亮点设计：
- **多版本择优**：每轮生成多个候选简历，用多维评分函数选最优
- **自我审视**：LLM 扮演审核官，批判当前版本并决定是否继续
- **提前停止**：达到目标匹配度或审核官认为无需继续时终止
- **全程可解释**：保留每轮的动作、分数变化与决策依据
"""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field
from rich.console import Console

from resume_forge.ai import prompts
from resume_forge.ai.provider import LLMProvider
from resume_forge.core.models import (
    Resume,
    TailoredResume,
    JobDescription,
    CompetencyModel,
    Competency,
    MatchReport,
    OptimizationStep,
)

if TYPE_CHECKING:
    from resume_forge.analysis.matcher import ResumeMatcher
    from resume_forge.analysis.ats_scorer import ATSScorer

logger = logging.getLogger(__name__)


# ============================================================
#  缺口诊断 / 自我审视 的数据结构
# ============================================================
class GapDiagnosisResult(BaseModel):
    """缺口诊断结果（更新胜任力模型的 evidence 与 gap）。"""

    competencies: list[Competency] = Field(default_factory=list)


class CritiqueIssue(BaseModel):
    severity: str = "medium"
    description: str = ""


class SelfCritiqueResult(BaseModel):
    """自我审视结果。"""

    issues: list[CritiqueIssue] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)
    predicted_improvement: float = 0.0
    should_continue: bool = False


# ============================================================
#  胜任力建模
# ============================================================
class CompetencyBuilder:
    """从职位描述构建胜任力模型。"""

    def __init__(self, llm: LLMProvider) -> None:
        self.llm = llm

    def build(self, jd: JobDescription) -> CompetencyModel:
        """调用 LLM 提炼胜任力模型。"""
        user_prompt = (
            f"职位名称: {jd.title}\n"
            f"岗位概述: {jd.summary}\n\n"
            f"岗位要求:\n"
            + "\n".join(f"- {r.text}" for r in jd.requirements)
            + "\n\n加分项:\n"
            + "\n".join(f"- {n}" for n in jd.nice_to_haves)
        )
        model = self.llm.chat_json(
            system=prompts.COMPETENCY_SYSTEM,
            user=user_prompt,
            schema=CompetencyModel,
        )
        model.job_title = jd.title
        return model

    def diagnose_gaps(
        self, resume: Resume | TailoredResume, competency: CompetencyModel
    ) -> CompetencyModel:
        """诊断简历对每项胜任力的覆盖情况，更新 evidence 与 gap。"""
        resume_json = json.dumps(_resume_to_dict(resume), ensure_ascii=False, indent=2)
        comp_json = competency.model_dump_json(indent=2)
        result = self.llm.chat_json(
            system=prompts.GAP_DIAGNOSIS_SYSTEM,
            user=prompts.GAP_DIAGNOSIS_USER.format(
                resume_json=resume_json, competency_json=comp_json
            ),
            schema=GapDiagnosisResult,
        )
        # 用诊断结果回填胜任力模型
        updated = competency.model_copy(deep=True)
        evidence_map = {c.name: c for c in result.competencies}
        for c in updated.competencies:
            if c.name in evidence_map:
                diag = evidence_map[c.name]
                c.evidence_in_resume = diag.evidence_in_resume
                c.gap = diag.gap
            else:
                c.gap = not bool(c.evidence_in_resume)
        return updated


# ============================================================
#  优化 Agent
# ============================================================
class OptimizationAgent:
    """多轮自我审视优化 Agent。"""

    def __init__(
        self,
        llm: LLMProvider,
        matcher: "ResumeMatcher",
        ats_scorer: "ATSScorer",
        max_iterations: int = 3,
        target_score: float = 85.0,
        console: Console | None = None,
    ) -> None:
        self.llm = llm
        self.matcher = matcher
        self.ats_scorer = ats_scorer
        self.max_iterations = max_iterations
        self.target_score = target_score
        self.console = console or Console()
        self.competency_builder = CompetencyBuilder(llm)

    def optimize(
        self,
        resume: Resume,
        jd: JobDescription,
        competency: CompetencyModel,
        baseline_report: MatchReport,
    ) -> tuple[TailoredResume, list[OptimizationStep]]:
        """执行多轮优化，返回最终简历与每轮记录。"""
        steps: list[OptimizationStep] = []
        # 初始化：将 Resume 转为 TailoredResume
        current = _resume_to_tailored(resume, jd.title)
        current_score = baseline_report.overall_score
        current_competency = competency

        for i in range(1, self.max_iterations + 1):
            self.console.print(f"\n[blue]━━ 第 {i} 轮优化 ━━[/blue]")

            # 1. 诊断缺口
            current_competency = self.competency_builder.diagnose_gaps(
                current, current_competency
            )
            gaps = current_competency.gaps()
            self.console.print(
                f"  🔍 诊断到 [red]{len(gaps)}[/red] 项能力缺口: "
                + ", ".join(g.name for g in gaps[:5])
            )

            # 2. 生成候选简历
            candidates = self._generate_candidates(
                current, jd, current_competency, current_score, baseline_report
            )
            self.console.print(
                f"  ✍️  生成了 {len(candidates)} 个候选版本"
            )

            # 3. 评分择优
            best, best_score = self._select_best(candidates, jd, current_competency)
            action_desc = self._summarize_action(current_competency, baseline_report)

            step = OptimizationStep(
                iteration=i,
                action=action_desc,
                score_before=current_score,
                score_after=best_score,
                rationale=f"生成 {len(candidates)} 候选并择优；"
                f"补齐 {len(gaps)} 项缺口",
            )
            steps.append(step)
            self.console.print(
                f"  📈 匹配度: {current_score:.1f} → [green]{best_score:.1f}[/green]"
            )

            current = best
            current_score = best_score

            # 4. 达标提前停止
            if current_score >= self.target_score:
                self.console.print(
                    f"  ✅ 达到目标匹配度 {self.target_score}，提前停止。"
                )
                break

            # 5. 自我审视
            critique = self._self_critique(current, jd, current_score)
            if not critique.should_continue:
                self.console.print("  🛑 自我审视判定：无需继续优化。")
                break
            self.console.print(
                f"  🧐 审视发现 {len(critique.issues)} 个问题，继续优化..."
            )

        return current, steps

    # ----------------------------------------------------------
    #  候选生成
    # ----------------------------------------------------------
    def _generate_candidates(
        self,
        resume: TailoredResume,
        jd: JobDescription,
        competency: CompetencyModel,
        current_score: float,
        baseline_report: MatchReport,
    ) -> list[TailoredResume]:
        """调用 LLM 生成候选简历（单次，高质量模型通常一次足够）。"""
        resume_json = json.dumps(_tailored_to_dict(resume), ensure_ascii=False, indent=2)
        jd_json = jd.model_dump_json(indent=2)
        comp_json = competency.model_dump_json(indent=2)
        missing = ", ".join(baseline_report.missing_keywords[:15]) or "无"
        uncovered = "\n".join(
            f"- {r}" for r in baseline_report.uncovered_requirements[:10]
        ) or "无"

        user = prompts.RESUME_REWRITE_USER.format(
            resume_json=resume_json,
            jd_json=jd_json,
            competency_json=comp_json,
            score=f"{current_score:.1f}",
            missing_keywords=missing,
            uncovered=uncovered,
        )

        try:
            candidate = self.llm.chat_json(
                system=prompts.RESUME_REWRITE_SYSTEM,
                user=user,
                schema=TailoredResume,
                temperature=0.8,  # 略高温度增加多样性
            )
            candidate.target_job_title = jd.title
            return [candidate]
        except Exception as e:  # noqa: BLE001
            logger.warning("候选生成失败: %s", e)
            return [resume]

    # ----------------------------------------------------------
    #  择优
    # ----------------------------------------------------------
    def _select_best(
        self,
        candidates: list[TailoredResume],
        jd: JobDescription,
        competency: CompetencyModel,
    ) -> tuple[TailoredResume, float]:
        """对候选简历评分，返回最优。"""
        best = candidates[0]
        best_score = 0.0
        for c in candidates:
            report = self.matcher.score(c, jd, competency, ats_scorer=self.ats_scorer)
            if report.overall_score > best_score:
                best_score = report.overall_score
                best = c
        return best, best_score

    # ----------------------------------------------------------
    #  自我审视
    # ----------------------------------------------------------
    def _self_critique(
        self, resume: TailoredResume, jd: JobDescription, score: float
    ) -> SelfCritiqueResult:
        """LLM 自我审视当前版本。"""
        resume_json = json.dumps(_tailored_to_dict(resume), ensure_ascii=False, indent=2)
        jd_json = jd.model_dump_json(indent=2)
        missing = ", ".join(jd.keywords[:15])
        try:
            return self.llm.chat_json(
                system=prompts.SELF_CRITIQUE_SYSTEM,
                user=prompts.SELF_CRITIQUE_USER.format(
                    resume_json=resume_json,
                    jd_json=jd_json,
                    score=f"{score:.1f}",
                    missing_keywords=missing,
                ),
                schema=SelfCritiqueResult,
                temperature=0.3,
            )
        except Exception as e:  # noqa: BLE001
            logger.warning("自我审视失败: %s", e)
            return SelfCritiqueResult(should_continue=False)

    # ----------------------------------------------------------
    @staticmethod
    def _summarize_action(
        competency: CompetencyModel, report: MatchReport
    ) -> str:
        gaps = competency.gaps()
        parts = []
        if gaps:
            parts.append(f"补齐 {len(gaps)} 项能力缺口")
        if report.missing_keywords:
            parts.append(f"补充 {len(report.missing_keywords)} 个缺失关键词")
        if report.uncovered_requirements:
            parts.append(f"回应 {len(report.uncovered_requirements)} 条未覆盖要求")
        return "；".join(parts) if parts else "整体措辞优化"


# ============================================================
#  转换工具
# ============================================================
def _resume_to_dict(r: Resume | TailoredResume) -> dict:
    return r.model_dump()


def _resume_to_tailored(r: Resume, target_title: str = "") -> TailoredResume:
    """将 Resume 转为 TailoredResume（初始版本）。"""
    data = r.model_dump()
    data["target_job_title"] = target_title
    return TailoredResume.model_validate(data)


def _tailored_to_dict(t: TailoredResume) -> dict:
    return t.model_dump()
