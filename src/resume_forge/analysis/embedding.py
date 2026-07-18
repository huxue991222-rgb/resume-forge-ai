"""
语义嵌入与相似度
================

提供文本语义相似度计算，用于衡量简历与岗位描述的语义匹配程度。

策略（双引擎，自动降级）：
1. 首选 LLM Embedding（如 OpenAI text-embedding）+ 余弦相似度
2. 若 Embedding 接口不可用，自动降级为 TF-IDF + 余弦相似度

确保在任何环境下都能给出合理的语义分。
"""

from __future__ import annotations

import logging
from typing import Sequence

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity as _cos_sim

from resume_forge.ai.provider import LLMProvider

logger = logging.getLogger(__name__)


class EmbeddingEngine:
    """语义相似度引擎（LLM Embedding 优先，TF-IDF 降级）。"""

    def __init__(self, llm: LLMProvider | None = None) -> None:
        self.llm = llm
        self._embed_available: bool | None = None  # None=未探测

    def similarity(self, text_a: str, text_b: str) -> float:
        """计算两段文本的语义相似度，返回 0-1。"""
        # 尝试 LLM embedding
        if self.llm is not None and self._embed_available is not False:
            try:
                emb = self.llm.embed([text_a, text_b])
                if emb and len(emb) == 2:
                    self._embed_available = True
                    return float(self._cosine(emb[0], emb[1]))
            except Exception as e:  # noqa: BLE001
                logger.info("LLM Embedding 不可用，降级 TF-IDF: %s", e)
                self._embed_available = False

        # 降级：TF-IDF
        return self._tfidf_similarity(text_a, text_b)

    def similarity_matrix(
        self, texts_a: Sequence[str], texts_b: Sequence[str]
    ) -> np.ndarray:
        """批量计算相似度矩阵（行=a，列=b）。

        使用 TF-IDF 以保证大批量下的效率与可用性。
        """
        if not texts_a or not texts_b:
            return np.zeros((len(texts_a), len(texts_b)))
        return self._tfidf_matrix(texts_a, texts_b)

    # ----------------------------------------------------------
    @staticmethod
    def _cosine(a: list[float], b: list[float]) -> float:
        a_arr = np.array(a, dtype=float)
        b_arr = np.array(b, dtype=float)
        denom = np.linalg.norm(a_arr) * np.linalg.norm(b_arr)
        if denom == 0:
            return 0.0
        return float(np.dot(a_arr, b_arr) / denom)

    @staticmethod
    def _tfidf_similarity(text_a: str, text_b: str) -> float:
        if not text_a or not text_b:
            return 0.0
        try:
            vec = TfidfVectorizer()
            tfidf = vec.fit_transform([text_a, text_b])
            sim = _cos_sim(tfidf[0:1], tfidf[1:2])[0, 0]
            return float(max(0.0, sim))
        except ValueError:
            return 0.0

    @staticmethod
    def _tfidf_matrix(
        texts_a: Sequence[str], texts_b: Sequence[str]
    ) -> np.ndarray:
        try:
            vec = TfidfVectorizer()
            tfidf = vec.fit_transform(list(texts_a) + list(texts_b))
            mat = _cos_sim(tfidf[: len(texts_a)], tfidf[len(texts_a):])
            return np.clip(mat, 0, 1)
        except ValueError:
            return np.zeros((len(texts_a), len(texts_b)))
