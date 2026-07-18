"""
职位描述解析器
==============

将职位描述文本解析为结构化 JobDescription。

流程：
1. 接收原始 JD 文本（可为完整招聘启事）
2. LLM 结构化抽取（chat_json → JobDescription）
3. 提取 ATS 核心关键词
"""

from __future__ import annotations

import logging

from resume_forge.ai import prompts
from resume_forge.ai.provider import LLMProvider
from resume_forge.core.models import JobDescription

logger = logging.getLogger(__name__)


class JDParser:
    """职位描述结构化解析器。"""

    def __init__(self, llm: LLMProvider) -> None:
        self.llm = llm

    def parse(self, text: str) -> JobDescription:
        """解析职位描述文本为 JobDescription。

        Parameters
        ----------
        text : 职位描述全文（可为多段）

        Returns
        -------
        JobDescription
        """
        text = text.strip()
        if not text:
            raise ValueError("职位描述文本为空")

        jd = self.llm.chat_json(
            system=prompts.JD_PARSE_SYSTEM,
            user=self._build_user_prompt(text),
            schema=JobDescription,
            temperature=0.1,
        )
        jd.raw_text = text

        # 若 LLM 未提取足够关键词，用本地兜底补充
        if len(jd.keywords) < 5:
            from resume_forge.analysis.keywords import KeywordExtractor
            jd.keywords = KeywordExtractor().extract(jd.raw_text, topk=15)

        logger.info("JD 解析完成: %s, 关键词 %d 个", jd.title, len(jd.keywords))
        return jd

    @staticmethod
    def _build_user_prompt(text: str) -> str:
        return (
            "请将以下职位描述解析为结构化 JSON：\n\n"
            "```\n"
            f"{text}\n"
            "```"
        )
