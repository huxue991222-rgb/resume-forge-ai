"""
高级用法示例
============

展示 ResumeForge AI 的高级能力：
- 自定义配置与主题
- 分步调用各子模块
- 多主题简历生成
- 仅评分不修改
- 编程式访问匹配报告

运行: python examples/advanced_usage.py
"""

from pathlib import Path

from rich.console import Console
from rich.table import Table

from resume_forge import ResumeForge
from resume_forge.core.config import Settings, LLMConfig, AgentConfig
from resume_forge.generator.resume_builder import ResumeBuilder


def main():
    console = Console()

    # ---- 1. 自定义配置 ----
    settings = Settings(
        llm=LLMConfig(
            provider="deepseek",
            api_key="sk-your-key",          # 替换为你的 Key
            base_url="https://api.deepseek.com/v1",
            model="deepseek-chat",
            temperature=0.7,
        ),
        agent=AgentConfig(
            max_iterations=4,                # 增加迭代轮数，追求更高匹配度
            target_score=90,                 # 目标 90 分
        ),
    )

    forge = ResumeForge(settings=settings, console=console)

    resume_path = "my_resume.docx"
    jd_text = Path("job_description.txt").read_text(encoding="utf-8")

    # ---- 2. 分步调用，精细控制 ----
    console.print("\n[bold cyan]步骤 1: 解析简历[/bold cyan]")
    resume = forge.parse_resume(resume_path)

    console.print("\n[bold cyan]步骤 2: 解析职位描述[/bold cyan]")
    jd = forge.parse_jd(jd_text)
    console.print(f"  职位: {jd.title}")
    console.print(f"  关键词: {', '.join(jd.keywords[:10])}")

    console.print("\n[bold cyan]步骤 3: 胜任力建模[/bold cyan]")
    competency = forge.build_competency_model(jd)

    table = Table(title="胜任力模型")
    table.add_column("能力", style="cyan")
    table.add_column("类别")
    table.add_column("等级")
    table.add_column("权重", justify="right")
    for c in competency.competencies:
        table.add_row(c.name, c.category, c.required_level.value, f"{c.importance:.2f}")
    console.print(table)

    console.print("\n[bold cyan]步骤 4: 基线评分[/bold cyan]")
    baseline = forge.score_match(resume, jd, competency)
    console.print(f"  基线匹配度: {baseline.overall_score:.1f} ({baseline.grade})")

    # ---- 3. 多主题生成 ----
    console.print("\n[bold cyan]步骤 5: 多主题简历生成[/bold cyan]")
    # 完整优化
    result = forge.tailor(resume_path, jd_text)

    # 用不同主题重新生成
    for theme in ["professional", "elegant", "modern"]:
        builder = ResumeBuilder(theme=theme)
        out = f"output/tailored_{theme}.docx"
        builder.build(result.tailored_resume, out)
        console.print(f"  [{theme}] 已生成: {out}")

    # ---- 4. 评分对比 ----
    console.print("\n[bold green]✨ 优化结果[/bold green]")
    console.print(
        f"  {result.match_report_before.overall_score:.1f} "
        f"→ {result.match_report_after.overall_score:.1f} "
        f"(+{result.improvement:.1f}, {result.match_report_after.grade})"
    )

    # ---- 5. 导出详细报告 ----
    report_path = forge.save_report(result, "output/detailed_report.md")
    console.print(f"\n  详细报告: {report_path}")


if __name__ == "__main__":
    main()
