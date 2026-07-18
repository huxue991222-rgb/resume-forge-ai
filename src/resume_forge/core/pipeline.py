"""
主流程编排
==========

ResumeForge 是整个引擎的入口，串联解析、分析、AI 优化、生成四大子系统，
形成一个 **Agentic 多轮优化管线**：

    Word 简历 ──┐
                ├─→ 解析 ──→ 胜任力建模 ──→ 匹配评分(基线)
    JD 文本  ──┘                                │
                                                 ▼
                                    ┌──── Agentic 优化循环 ────┐
                                    │  1. 诊断缺口              │
                                    │  2. LLM 重写简历          │
                                    │  3. 重新评分              │
                                    │  4. 择优 / 自我审视       │
                                    └──────────────────────────┘
                                                 │
                                                 ▼
                                    匹配报告 + 定制简历 ──→ 生成 Word

亮点
----
- 多轮自我审视：模拟资深猎头反复打磨简历
- 多版本择优：每轮生成多个候选，用评分函数选最优
- 提前停止：达到目标匹配度即终止，避免过度优化
- 全程可解释：保留每轮优化的动作与分数变化
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel

from resume_forge.core.config import Settings, load_settings
from resume_forge.core.models import (
    Resume,
    JobDescription,
    CompetencyModel,
    MatchReport,
    TailoredResume,
    OptimizationResult,
    OptimizationStep,
)


class ResumeForge:
    """简历定制引擎主入口。

    Parameters
    ----------
    settings : 配置对象，为 None 时从 .env 自动加载。
    console  : 可选的 Rich 控制台，用于美化输出。
    """

    def __init__(
        self,
        settings: Optional[Settings] = None,
        console: Optional[Console] = None,
    ) -> None:
        self.settings = settings or load_settings()
        self.console = console or Console()
        self._setup_directories()

        # 延迟初始化子模块，避免启动时不必要的开销与循环依赖
        self._llm = None
        self._resume_parser = None
        self._jd_parser = None
        self._competency_builder = None
        self._matcher = None
        self._ats_scorer = None
        self._agent = None
        self._builder = None

    # ----------------------------------------------------------
    #  懒加载子模块
    # ----------------------------------------------------------
    def _setup_directories(self) -> None:
        self.settings.output_dir.mkdir(parents=True, exist_ok=True)

    @property
    def llm(self):
        if self._llm is None:
            from resume_forge.ai.provider import LLMProvider
            self._llm = LLMProvider(self.settings.llm)
        return self._llm

    @property
    def resume_parser(self):
        if self._resume_parser is None:
            from resume_forge.parsers.resume_parser import ResumeParser
            self._resume_parser = ResumeParser(self.llm)
        return self._resume_parser

    @property
    def jd_parser(self):
        if self._jd_parser is None:
            from resume_forge.parsers.jd_parser import JDParser
            self._jd_parser = JDParser(self.llm)
        return self._jd_parser

    @property
    def competency_builder(self):
        if self._competency_builder is None:
            from resume_forge.ai.agent import CompetencyBuilder
            self._competency_builder = CompetencyBuilder(self.llm)
        return self._competency_builder

    @property
    def matcher(self):
        if self._matcher is None:
            from resume_forge.analysis.matcher import ResumeMatcher
            self._matcher = ResumeMatcher(self.llm)
        return self._matcher

    @property
    def ats_scorer(self):
        if self._ats_scorer is None:
            from resume_forge.analysis.ats_scorer import ATSScorer
            self._ats_scorer = ATSScorer()
        return self._ats_scorer

    @property
    def agent(self):
        if self._agent is None:
            from resume_forge.ai.agent import OptimizationAgent
            self._agent = OptimizationAgent(
                llm=self.llm,
                matcher=self.matcher,
                ats_scorer=self.ats_scorer,
                max_iterations=self.settings.agent.max_iterations,
                target_score=self.settings.agent.target_score,
                console=self.console,
            )
        return self._agent

    @property
    def builder(self):
        if self._builder is None:
            from resume_forge.generator.resume_builder import ResumeBuilder
            self._builder = ResumeBuilder()
        return self._builder

    # ----------------------------------------------------------
    #  公开 API
    # ----------------------------------------------------------
    def parse_resume(self, source: str | Path) -> Resume:
        """解析 Word 简历为结构化 Resume。"""
        self.console.print(f"[cyan]📄 解析简历:[/cyan] {source}")
        return self.resume_parser.parse(source)

    def parse_jd(self, text: str) -> JobDescription:
        """解析职位描述文本为结构化 JobDescription。"""
        self.console.print("[cyan]📋 解析职位描述...[/cyan]")
        return self.jd_parser.parse(text)

    def build_competency_model(self, jd: JobDescription) -> CompetencyModel:
        """从 JD 抽取胜任力模型。"""
        self.console.print("[cyan]🎯 构建胜任力模型...[/cyan]")
        return self.competency_builder.build(jd)

    def score_match(
        self,
        resume: Resume | TailoredResume,
        jd: JobDescription,
        competency: CompetencyModel,
    ) -> MatchReport:
        """计算简历与岗位的匹配度报告。"""
        return self.matcher.score(resume, jd, competency, ats_scorer=self.ats_scorer)

    def tailor(
        self,
        resume_path: str | Path,
        jd_text: str,
        output_path: Optional[str | Path] = None,
    ) -> OptimizationResult:
        """一键定制：完整执行 Agentic 优化管线。

        Parameters
        ----------
        resume_path : 原始 Word 简历路径
        jd_text     : 目标岗位描述文本
        output_path : 输出 Word 路径，默认 output/tailored_resume.docx

        Returns
        -------
        OptimizationResult
        """
        self._print_banner()

        # 1. 解析输入
        resume = self.parse_resume(resume_path)
        jd = self.parse_jd(jd_text)

        # 2. 胜任力建模
        competency = self.build_competency_model(jd)

        # 3. 基线匹配评分
        self.console.print("\n[yellow]📊 计算基线匹配度...[/yellow]")
        report_before = self.score_match(resume, jd, competency)
        self._print_score("优化前", report_before)

        # 4. Agentic 多轮优化
        self.console.print("\n[magenta]🤖 启动 Agentic 优化引擎...[/magenta]")
        tailored, steps = self.agent.optimize(resume, jd, competency, report_before)

        # 5. 优化后评分
        report_after = self.score_match(tailored, jd, competency)
        self._print_score("优化后", report_after)

        # 6. 组装结果
        result = OptimizationResult(
            tailored_resume=tailored,
            match_report_before=report_before,
            match_report_after=report_after,
            competency_model=competency,
            job_description=jd,
            original_resume=resume,
            iterations=len(steps),
            improvement=report_after.overall_score - report_before.overall_score,
        )

        # 7. 生成 Word
        if output_path is None:
            output_path = self.settings.output_dir / "tailored_resume.docx"
        self.console.print(f"\n[green]📝 生成定制简历...[/green]")
        self.builder.build(tailored, output_path)
        self.console.print(f"[green bold]✅ 已保存:[/green bold] {output_path}")

        self._print_summary(result)
        return result

    def save_report(self, result: OptimizationResult, path: Optional[str | Path] = None) -> Path:
        """将匹配报告导出为 Markdown。"""
        from resume_forge.generator.resume_builder import ReportRenderer
        if path is None:
            path = self.settings.output_dir / "match_report.md"
        renderer = ReportRenderer()
        renderer.render(result, path)
        return Path(path)

    # ----------------------------------------------------------
    #  内部展示
    # ----------------------------------------------------------
    def _print_banner(self) -> None:
        self.console.print(
            Panel.fit(
                "[bold cyan]ResumeForge AI[/bold cyan]\n"
                "[dim]智能简历定制引擎 · Agentic Optimization[/dim]",
                border_style="cyan",
            )
        )

    def _print_score(self, label: str, report: MatchReport) -> None:
        b = report.breakdown
        self.console.print(
            f"  {label}: [bold]{report.overall_score:.1f}[/bold] "
            f"({report.grade})  "
            f"语义 {b.semantic:.0f} · 关键词 {b.keyword:.0f} · "
            f"胜任力 {b.competency:.0f} · ATS {b.ats:.0f}"
        )

    def _print_summary(self, result: OptimizationResult) -> None:
        self.console.print(
            Panel(
                f"[bold]优化完成[/bold]\n"
                f"迭代轮数: {result.iterations}\n"
                f"匹配度: {result.match_report_before.overall_score:.1f} "
                f"→ [green]{result.match_report_after.overall_score:.1f}[/green] "
                f"(+{result.improvement:.1f})\n"
                f"最终等级: [bold green]{result.match_report_after.grade}[/bold green]",
                title="✨ 优化总结",
                border_style="green",
            )
        )
