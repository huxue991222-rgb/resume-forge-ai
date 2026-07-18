"""
Word 简历生成器
===============

将 TailoredResume 渲染为排版精美、ATS 友好的 Word (.docx) 文档。

设计要点：
- 多主题支持（professional / elegant / modern）
- 中英文混排字体处理
- 板块化排版：姓名 → 联系方式 → 简介 → 经历 → 项目 → 技能 → 教育
- 精确的字号、颜色、间距控制
- 日期右对齐、要点项目符号
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from resume_forge.core.models import (
    TailoredResume,
    OptimizationResult,
    Experience,
    Project,
    SkillGroup,
)
from resume_forge.generator.templates import (
    ColorScheme,
    Typography,
    Layout,
    get_theme,
)

logger = logging.getLogger(__name__)


class ResumeBuilder:
    """Word 简历生成器。"""

    def __init__(self, theme: str = "professional") -> None:
        self.colors, self.typo, self.layout = get_theme(theme)

    def build(
        self,
        resume: TailoredResume,
        output_path: str | Path,
    ) -> Path:
        """生成 Word 简历文件。"""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        doc = Document()
        self._setup_page(doc)
        self._render_header(doc, resume)
        self._render_summary(doc, resume)
        self._render_experiences(doc, resume)
        self._render_projects(doc, resume)
        self._render_skills(doc, resume)
        self._render_education(doc, resume)
        self._render_extras(doc, resume)

        doc.save(str(path))
        logger.info("简历已生成: %s", path)
        return path

    # ----------------------------------------------------------
    #  页面与基础样式
    # ----------------------------------------------------------
    def _setup_page(self, doc: Document) -> None:
        sec = doc.sections[0]
        L = self.layout
        sec.top_margin = Cm(L.margin_top)
        sec.bottom_margin = Cm(L.margin_bottom)
        sec.left_margin = Cm(L.margin_left)
        sec.right_margin = Cm(L.margin_right)
        # 默认正文样式
        normal = doc.styles["Normal"]
        normal.font.name = self.typo.body_font
        normal.font.size = Pt(self.typo.body_size)
        normal.font.color.rgb = RGBColor.from_string(self.colors.dark)
        self._set_east_asian(normal.font, self.typo.cn_body_font)

    def _set_east_asian(self, font, cn_font: str) -> None:
        """设置中文字体（东亚字体属性）。"""
        rpr = font.element
        if rpr is not None:
            rfonts = rpr.find(qn("w:rFonts"))
            if rfonts is None:
                rfonts = rpr.makeelement(qn("w:rFonts"), {})
                rpr.append(rfonts)
            rfonts.set(qn("w:eastAsia"), cn_font)

    # ----------------------------------------------------------
    #  各板块渲染
    # ----------------------------------------------------------
    def _render_header(self, doc: Document, r: TailoredResume) -> None:
        c = r.contact
        # 姓名
        if c.name:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.space_after = Pt(2)
            run = p.add_run(c.name)
            run.bold = True
            run.font.size = Pt(self.typo.name_size)
            run.font.color.rgb = RGBColor.from_string(self.colors.primary)
            self._set_east_asian(run.font, self.typo.cn_heading_font)

        # 目标岗位
        if r.target_job_title:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.space_after = Pt(2)
            run = p.add_run(f"求职意向：{r.target_job_title}")
            run.font.size = Pt(self.typo.title_size)
            run.font.color.rgb = RGBColor.from_string(self.colors.secondary)
            self._set_east_asian(run.font, self.typo.cn_body_font)

        # 联系方式（一行）
        contacts = []
        if c.email:
            contacts.append(c.email)
        if c.phone:
            contacts.append(c.phone)
        if c.location:
            contacts.append(c.location)
        if c.website:
            contacts.append(c.website)
        if c.linkedin:
            contacts.append(c.linkedin)
        if c.github:
            contacts.append(c.github)
        if contacts:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.space_after = Pt(4)
            run = p.add_run("  ·  ".join(contacts))
            run.font.size = Pt(self.typo.small_size)
            run.font.color.rgb = RGBColor.from_string(self.colors.gray)
            self._set_east_asian(run.font, self.typo.cn_body_font)

        self._add_divider(doc)

    def _render_summary(self, doc: Document, r: TailoredResume) -> None:
        if not r.summary:
            return
        self._add_section_title(doc, "个人简介")
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(self.layout.space_after_bullet)
        run = p.add_run(r.summary)
        run.font.size = Pt(self.typo.body_size)
        self._set_east_asian(run.font, self.typo.cn_body_font)

    def _render_experiences(self, doc: Document, r: TailoredResume) -> None:
        if not r.experiences:
            return
        self._add_section_title(doc, "工作经历")
        for exp in r.experiences:
            self._add_experience_block(doc, exp)

    def _render_projects(self, doc: Document, r: TailoredResume) -> None:
        if not r.projects:
            return
        self._add_section_title(doc, "项目经历")
        for proj in r.projects:
            self._add_project_block(doc, proj)

    def _render_skills(self, doc: Document, r: TailoredResume) -> None:
        if not r.skills:
            return
        self._add_section_title(doc, "专业技能")
        for group in r.skills:
            self._add_skill_group(doc, group)

    def _render_education(self, doc: Document, r: TailoredResume) -> None:
        if not r.educations:
            return
        self._add_section_title(doc, "教育背景")
        for edu in r.educations:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            # 学校 + 学位
            left = f"{edu.school}" + (f" · {edu.degree}" if edu.degree else "")
            if edu.major:
                left += f" · {edu.major}"
            run = p.add_run(left)
            run.bold = True
            run.font.size = Pt(self.typo.title_size)
            run.font.color.rgb = RGBColor.from_string(self.colors.dark)
            self._set_east_asian(run.font, self.typo.cn_body_font)
            # 日期
            if edu.start_date or edu.end_date:
                date_str = f"{edu.start_date} - {edu.end_date}".strip(" -")
                self._add_right_aligned(p, date_str)
            if edu.gpa:
                p2 = doc.add_paragraph()
                p2.paragraph_format.space_after = Pt(2)
                run = p2.add_run(f"GPA: {edu.gpa}")
                run.font.size = Pt(self.typo.small_size)
                run.font.color.rgb = RGBColor.from_string(self.colors.gray)
            if edu.honors:
                p2 = doc.add_paragraph()
                p2.paragraph_format.space_after = Pt(2)
                run = p2.add_run("荣誉： " + "；".join(edu.honors))
                run.font.size = Pt(self.typo.small_size)
                run.font.color.rgb = RGBColor.from_string(self.colors.gray)
                self._set_east_asian(run.font, self.typo.cn_body_font)

    def _render_extras(self, doc: Document, r: TailoredResume) -> None:
        if r.certifications:
            self._add_section_title(doc, "证书认证")
            p = doc.add_paragraph()
            run = p.add_run(" · ".join(r.certifications))
            run.font.size = Pt(self.typo.body_size)
            self._set_east_asian(run.font, self.typo.cn_body_font)
        if r.languages:
            self._add_section_title(doc, "语言能力")
            p = doc.add_paragraph()
            run = p.add_run(" · ".join(r.languages))
            run.font.size = Pt(self.typo.body_size)
            self._set_east_asian(run.font, self.typo.cn_body_font)

    # ----------------------------------------------------------
    #  子元素渲染
    # ----------------------------------------------------------
    def _add_section_title(self, doc: Document, title: str) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(title)
        run.bold = True
        run.font.size = Pt(self.typo.section_size)
        run.font.color.rgb = RGBColor.from_string(self.colors.primary)
        self._set_east_asian(run.font, self.typo.cn_heading_font)
        # 标题下分割线
        self._add_divider(doc, color=self.colors.light_gray)

    def _add_experience_block(self, doc: Document, exp: Experience) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        # 公司 + 职位
        left = ""
        if exp.title:
            left += exp.title
        if exp.company:
            left += f"  |  {exp.company}"
        if exp.location:
            left += f"  ·  {exp.location}"
        run = p.add_run(left)
        run.bold = True
        run.font.size = Pt(self.typo.title_size)
        run.font.color.rgb = RGBColor.from_string(self.colors.dark)
        self._set_east_asian(run.font, self.typo.cn_body_font)
        # 日期右对齐
        if exp.start_date or exp.end_date:
            date_str = f"{exp.start_date} - {exp.end_date}".strip(" -")
            self._add_right_aligned(p, date_str)
        # 要点
        for b in exp.bullets:
            self._add_bullet(doc, b)

    def _add_project_block(self, doc: Document, proj: Project) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        left = proj.name
        if proj.role:
            left += f"  |  {proj.role}"
        run = p.add_run(left)
        run.bold = True
        run.font.size = Pt(self.typo.title_size)
        run.font.color.rgb = RGBColor.from_string(self.colors.dark)
        self._set_east_asian(run.font, self.typo.cn_body_font)
        if proj.tech_stack:
            run = p.add_run(f"   [{', '.join(proj.tech_stack)}]")
            run.font.size = Pt(self.typo.small_size)
            run.font.color.rgb = RGBColor.from_string(self.colors.accent)
        if proj.description:
            p2 = doc.add_paragraph()
            p2.paragraph_format.space_after = Pt(2)
            run = p2.add_run(proj.description)
            run.font.size = Pt(self.typo.body_size)
            run.font.color.rgb = RGBColor.from_string(self.colors.gray)
            self._set_east_asian(run.font, self.typo.cn_body_font)
        for b in proj.bullets:
            self._add_bullet(doc, b)

    def _add_skill_group(self, doc: Document, group: SkillGroup) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        if group.category:
            run = p.add_run(f"{group.category}： ")
            run.bold = True
            run.font.size = Pt(self.typo.body_size)
            run.font.color.rgb = RGBColor.from_string(self.colors.secondary)
            self._set_east_asian(run.font, self.typo.cn_body_font)
        run = p.add_run(" · ".join(group.items))
        run.font.size = Pt(self.typo.body_size)
        self._set_east_asian(run.font, self.typo.cn_body_font)

    def _add_bullet(self, doc: Document, text: str) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.5)
        p.paragraph_format.space_after = Pt(self.layout.space_after_bullet)
        # 项目符号
        run = p.add_run("▪  ")
        run.font.color.rgb = RGBColor.from_string(self.colors.accent)
        run.font.size = Pt(self.typo.body_size)
        # 正文
        run = p.add_run(text)
        run.font.size = Pt(self.typo.body_size)
        self._set_east_asian(run.font, self.typo.cn_body_font)

    def _add_right_aligned(self, paragraph, text: str) -> None:
        """在同一段落追加右对齐文本（用制表符）。"""
        run = paragraph.add_run("\t" + text)
        run.font.size = Pt(self.typo.small_size)
        run.font.color.rgb = RGBColor.from_string(self.colors.gray)
        self._set_east_asian(run.font, self.typo.cn_body_font)

    def _add_divider(self, doc: Document, color: Optional[str] = None) -> None:
        """添加分割线段落。"""
        color = color or self.colors.secondary
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run("─" * 50)
        run.font.size = Pt(6)
        run.font.color.rgb = RGBColor.from_string(color)


# ============================================================
#  匹配报告渲染器
# ============================================================
class ReportRenderer:
    """将 OptimizationResult 渲染为 Markdown 匹配报告。"""

    def render(self, result: OptimizationResult, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        md = self._build_markdown(result)
        path.write_text(md, encoding="utf-8")
        return path

    def _build_markdown(self, r: OptimizationResult) -> str:
        before = r.match_report_before
        after = r.match_report_after
        comp = r.competency_model

        lines = [
            "# 📊 简历匹配度分析报告",
            "",
            f"> 目标岗位：**{r.job_description.title}**",
            f"> 生成引擎：ResumeForge AI · Agentic Optimization",
            "",
            "---",
            "",
            "## 一、匹配度总览",
            "",
            "| 维度 | 优化前 | 优化后 | 提升 |",
            "|------|--------|--------|------|",
            f"| **总分** | {before.overall_score:.1f} ({before.grade}) | "
            f"**{after.overall_score:.1f} ({after.grade})** | "
            f"+{r.improvement:.1f} |",
            f"| 语义相似度 | {before.breakdown.semantic:.1f} | "
            f"{after.breakdown.semantic:.1f} | "
            f"+{after.breakdown.semantic - before.breakdown.semantic:.1f} |",
            f"| 关键词覆盖 | {before.breakdown.keyword:.1f} | "
            f"{after.breakdown.keyword:.1f} | "
            f"+{after.breakdown.keyword - before.breakdown.keyword:.1f} |",
            f"| 胜任力覆盖 | {before.breakdown.competency:.1f} | "
            f"{after.breakdown.competency:.1f} | "
            f"+{after.breakdown.competency - before.breakdown.competency:.1f} |",
            f"| ATS 合规 | {before.breakdown.ats:.1f} | "
            f"{after.breakdown.ats:.1f} | "
            f"+{after.breakdown.ats - before.breakdown.ats:.1f} |",
            "",
            f"**优化迭代轮数**：{r.iterations}",
            "",
            "---",
            "",
            "## 二、Agentic 优化轨迹",
            "",
            "| 轮次 | 优化动作 | 分数变化 | 说明 |",
            "|------|----------|----------|------|",
        ]
        for step in r.tailored_resume.optimization_steps:
            delta = step.score_after - step.score_before
            lines.append(
                f"| {step.iteration} | {step.action} | "
                f"{step.score_before:.1f} → {step.score_after:.1f} "
                f"(+{delta:.1f}) | {step.rationale} |"
            )

        lines += [
            "",
            "---",
            "",
            "## 三、胜任力模型",
            "",
            f"共提炼 **{len(comp.competencies)}** 项核心胜任力：",
            "",
            "| 胜任力 | 类别 | 要求等级 | 权重 | 简历覆盖 |",
            "|--------|------|----------|------|----------|",
        ]
        for c in comp.competencies:
            cover = "✅ 已覆盖" if not c.gap else "⚠️ 存在缺口"
            lines.append(
                f"| {c.name} | {c.category} | {c.required_level.value} | "
                f"{c.importance:.2f} | {cover} |"
            )

        lines += [
            "",
            "---",
            "",
            "## 四、关键词分析",
            "",
            f"**已匹配关键词（{len(after.matched_keywords)}）**：",
            "",
            ", ".join(f"`{k}`" for k in after.matched_keywords) or "无",
            "",
            f"**缺失关键词（{len(after.missing_keywords)}）**：",
            "",
            ", ".join(f"`{k}`" for k in after.missing_keywords) or "无",
            "",
            "---",
            "",
            "## 五、改进建议",
            "",
        ]
        for i, s in enumerate(after.suggestions, 1):
            lines.append(f"{i}. {s}")

        lines += [
            "",
            "---",
            "",
            f"<sub>由 ResumeForge AI 自动生成 · 等级标准: A+ ≥90 · A ≥80 · B ≥70 · C ≥60 · D <60</sub>",
        ]
        return "\n".join(lines)
