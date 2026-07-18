"""
简历解析器
==========

将 Word (.docx) 简历解析为结构化 Resume 对象。

流程：
1. python-docx 读取 .docx，提取段落与表格文本
2. 文本清洗与重组
3. LLM 结构化抽取（chat_json → Resume）

支持 .docx 与纯文本（.txt）两种输入。
"""

from __future__ import annotations

import logging
from pathlib import Path

from docx import Document

from resume_forge.ai import prompts
from resume_forge.ai.provider import LLMProvider
from resume_forge.core.models import Resume

logger = logging.getLogger(__name__)


class ResumeParser:
    """Word 简历结构化解析器。"""

    def __init__(self, llm: LLMProvider) -> None:
        self.llm = llm

    def parse(self, source: str | Path) -> Resume:
        """解析简历文件为 Resume。

        Parameters
        ----------
        source : .docx 或 .txt 文件路径

        Returns
        -------
        Resume
        """
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"简历文件不存在: {path}")

        # 提取文本
        if path.suffix.lower() == ".docx":
            text = self._extract_from_docx(path)
        elif path.suffix.lower() in (".txt", ".md"):
            text = path.read_text(encoding="utf-8")
        else:
            # 尝试当 docx 读
            try:
                text = self._extract_from_docx(path)
            except Exception:
                text = path.read_text(encoding="utf-8", errors="ignore")

        logger.info("简历文本提取完成，共 %d 字符", len(text))

        # LLM 结构化
        resume = self.llm.chat_json(
            system=prompts.RESUME_PARSE_SYSTEM,
            user=self._build_user_prompt(text),
            schema=Resume,
            temperature=0.1,  # 解析任务用低温度保证稳定
        )
        resume.raw_text = text
        return resume

    # ----------------------------------------------------------
    @staticmethod
    def _extract_from_docx(path: Path) -> str:
        """从 .docx 提取全部文本（段落 + 表格）。"""
        doc = Document(str(path))
        parts: list[str] = []

        # 段落
        for para in doc.paragraphs:
            line = para.text.strip()
            if line:
                parts.append(line)

        # 表格（很多简历用表格排版）
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))

        return "\n".join(parts)

    @staticmethod
    def _build_user_prompt(text: str) -> str:
        return (
            "请将以下简历文本解析为结构化 JSON：\n\n"
            "```\n"
            f"{text}\n"
            "```"
        )
