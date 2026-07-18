"""
命令行入口
==========

提供友好的 CLI 交互：

    resume-forge tailor --resume my.docx --jd jd.txt --out tailored.docx
    resume-forge score  --resume my.docx --jd jd.txt
    resume-forge parse  --resume my.docx

支持从文件或标准输入读取 JD，结果输出 Word + Markdown 报告。
"""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel

from resume_forge.core.config import load_settings
from resume_forge.utils.logger import setup_logger

app = typer.Typer(
    name="resume-forge",
    help="ResumeForge AI — 智能简历定制引擎",
    add_completion=False,
    no_args_is_help=True,
)
console = Console()


@app.command()
def tailor(
    resume: str = typer.Option(..., "--resume", "-r", help="简历文件路径 (.docx/.txt)"),
    jd: str = typer.Option(
        None, "--jd", "-j", help="职位描述文件路径 (.txt)。省略则从 stdin 读取"
    ),
    jd_text: str = typer.Option(
        None, "--jd-text", help="直接传入职位描述文本"
    ),
    output: str = typer.Option(
        None, "--output", "-o", help="输出 Word 路径，默认 output/tailored_resume.docx"
    ),
    report: bool = typer.Option(True, "--report/--no-report", help="是否生成匹配报告"),
    theme: str = typer.Option("professional", "--theme", "-t", help="简历主题"),
    iterations: int = typer.Option(None, "--iterations", help="Agentic 最大迭代轮数"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="详细日志"),
):
    """🎯 一键定制：输入简历 + JD，输出针对性优化的新简历。"""
    setup_logger("DEBUG" if verbose else "INFO")
    settings = load_settings()
    if iterations:
        settings.agent.max_iterations = iterations

    from resume_forge.generator.resume_builder import ResumeBuilder
    from resume_forge.core.pipeline import ResumeForge

    forge = ResumeForge(settings=settings, console=console)
    # 替换默认 builder 为指定主题
    forge._builder = ResumeBuilder(theme=theme)

    # 读取 JD
    if jd_text:
        jd_content = jd_text
    elif jd:
        from resume_forge.utils.io import read_text
        jd_content = read_text(jd)
    else:
        console.print("[yellow]请粘贴职位描述，按 Ctrl+D (Unix) 或 Ctrl+Z (Windows) 结束：[/yellow]")
        import sys
        jd_content = sys.stdin.read()

    out_path = output or str(settings.output_dir / "tailored_resume.docx")
    result = forge.tailor(resume, jd_content, output_path=out_path)

    if report:
        report_path = forge.save_report(result)
        console.print(f"[green]📈 匹配报告:[/green] {report_path}")


@app.command()
def score(
    resume: str = typer.Option(..., "--resume", "-r", help="简历文件路径"),
    jd: str = typer.Option(..., "--jd", "-j", help="职位描述文件路径"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="详细日志"),
):
    """📊 仅评分：计算简历与岗位的匹配度，不修改简历。"""
    setup_logger("DEBUG" if verbose else "INFO")
    settings = load_settings()

    from resume_forge.utils.io import read_text
    from resume_forge.core.pipeline import ResumeForge

    forge = ResumeForge(settings=settings, console=console)
    resume_obj = forge.parse_resume(resume)
    jd_obj = forge.parse_jd(read_text(jd))
    comp = forge.build_competency_model(jd_obj)
    report = forge.score_match(resume_obj, jd_obj, comp)

    console.print(
        Panel(
            f"[bold]匹配度: {report.overall_score:.1f} / 100 ({report.grade})[/bold]\n"
            f"语义 {report.breakdown.semantic:.0f} · "
            f"关键词 {report.breakdown.keyword:.0f} · "
            f"胜任力 {report.breakdown.competency:.0f} · "
            f"ATS {report.breakdown.ats:.0f}",
            title="📊 匹配度报告",
            border_style="cyan",
        )
    )
    if report.missing_keywords:
        console.print(f"\n[yellow]缺失关键词:[/yellow] {', '.join(report.missing_keywords)}")
    if report.suggestions:
        console.print("\n[cyan]改进建议:[/cyan]")
        for i, s in enumerate(report.suggestions, 1):
            console.print(f"  {i}. {s}")


@app.command()
def parse(
    resume: str = typer.Option(..., "--resume", "-r", help="简历文件路径"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="详细日志"),
):
    """🔍 仅解析：将简历解析为结构化 JSON 输出。"""
    setup_logger("DEBUG" if verbose else "INFO")
    settings = load_settings()

    from resume_forge.core.pipeline import ResumeForge

    forge = ResumeForge(settings=settings, console=console)
    resume_obj = forge.parse_resume(resume)
    console.print_json(resume_obj.model_dump_json(indent=2))


if __name__ == "__main__":
    app()
