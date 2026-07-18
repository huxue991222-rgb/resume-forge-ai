"""
LLM Provider
============

统一封装 OpenAI 兼容接口，支持 OpenAI / DeepSeek / 通义千问 等。
提供：
- chat(): 结构化 JSON 对话（强制 JSON 输出 + Pydantic 校验）
- embed(): 文本向量化（语义匹配用）
- 重试与退避策略
"""

from __future__ import annotations

import json
import logging
from typing import Type, TypeVar

from openai import OpenAI
from pydantic import BaseModel, ValidationError
from tenacity import retry, stop_after_attempt, wait_exponential

from resume_forge.core.config import LLMConfig

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMProvider:
    """OpenAI 兼容 LLM 服务封装。"""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config
        if not config.is_configured:
            logger.warning("LLM API Key 未配置，请检查 .env 文件。")
        self._client = OpenAI(
            api_key=config.api_key or "not-configured",
            base_url=config.base_url or None,
        )
        # embed 模型名按服务商选择
        self._embed_model = self._pick_embed_model()

    def _pick_embed_model(self) -> str:
        """根据服务商选择默认 embedding 模型。"""
        return {
            "openai": "text-embedding-3-small",
            "deepseek": "text-embedding-3-small",  # DeepSeek 暂用 OpenAI 兼容
            "qwen": "text-embedding-v3",
        }.get(self.config.provider, "text-embedding-3-small")

    # ----------------------------------------------------------
    #  对话
    # ----------------------------------------------------------
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    def chat(self, system: str, user: str, temperature: float | None = None) -> str:
        """普通对话，返回纯文本。"""
        resp = self._client.chat.completions.create(
            model=self.config.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=temperature if temperature is not None else self.config.temperature,
            max_tokens=self.config.max_tokens,
        )
        return resp.choices[0].message.content or ""

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    def chat_json(
        self,
        system: str,
        user: str,
        schema: Type[T],
        temperature: float | None = None,
    ) -> T:
        """结构化对话：强制返回 JSON 并校验为 Pydantic 模型。

        Parameters
        ----------
        system : 系统提示
        user   : 用户输入
        schema : 期望的 Pydantic 模型类型
        """
        schema_hint = (
            f"\n\n[输出要求] 你必须返回一个合法 JSON 对象，"
            f"严格符合以下结构（不要输出任何额外文字、不要 markdown 代码块）：\n"
            f"{json.dumps(schema.model_json_schema(), ensure_ascii=False, indent=2)}"
        )
        content = self.chat(system + schema_hint, user, temperature=temperature)
        cleaned = self._strip_code_fence(content)
        try:
            return schema.model_validate_json(cleaned)
        except ValidationError:
            # 尝试从文本中抢救 JSON
            extracted = self._extract_json(cleaned)
            return schema.model_validate_json(extracted)

    # ----------------------------------------------------------
    #  向量化
    # ----------------------------------------------------------
    def embed(self, texts: list[str]) -> list[list[float]]:
        """批量文本向量化。"""
        if not texts:
            return []
        resp = self._client.embeddings.create(model=self._embed_model, input=texts)
        return [d.embedding for d in resp.data]

    def embed_one(self, text: str) -> list[float]:
        """单条文本向量化。"""
        return self.embed([text])[0]

    # ----------------------------------------------------------
    #  工具
    # ----------------------------------------------------------
    @staticmethod
    def _strip_code_fence(text: str) -> str:
        """移除可能的 ```json ... ``` 代码块包裹。"""
        text = text.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        return text

    @staticmethod
    def _extract_json(text: str) -> str:
        """从混杂文本中提取首个 JSON 对象。"""
        start = text.find("{")
        if start == -1:
            return text
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    return text[start : i + 1]
        return text[start:]
