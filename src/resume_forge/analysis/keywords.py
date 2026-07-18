"""
关键词提取
==========

基于 jieba 分词 + TF-IDF 的中英文关键词提取。
用于 ATS 关键词匹配与覆盖度计算。

作为 LLM 关键词提取的本地兜底方案，无需 API 调用，速度快。
"""

from __future__ import annotations

import re
from collections import Counter

import jieba
import jieba.analyse

# 英文技术词正则（连字符、点号、+ 等均合法，如 C++ / Node.js / CI/CD）
_EN_WORD = re.compile(r"[A-Za-z][A-Za-z0-9+#./_-]{1,30}")
# 噪声词
_STOPWORDS = {
    "the", "and", "for", "with", "you", "are", "our", "will", "this",
    "that", "from", "have", "has", "your", "all", "can", "not", "but",
    "的", "了", "和", "是", "在", "与", "或", "等", "为", "对", "及",
    "我们", "岗位", "职位", "工作", "公司", "团队", "能力", "具备", "熟悉",
    "了解", "优先", "相关", "以上", "以下", "能够", "负责", "参与",
}


class KeywordExtractor:
    """中英文混合关键词提取器。"""

    def __init__(self) -> None:
        # jieba TF-IDF 提取器
        self._tfidf = jieba.analyse.TFIDF()

    def extract(self, text: str, topk: int = 15) -> list[str]:
        """提取关键词。

        策略：中文用 jieba TF-IDF，英文用正则 + 词频，合并去重取 top。
        """
        if not text:
            return []

        # 中文关键词
        cn_keywords = self._tfidf.extract_tags(
            text, topK=topk, withWeight=False, allowPOS=(
                "n", "vn", "v", "nz", "eng", "nr", "ns", "nt"
            )
        )

        # 英文关键词
        en_words = [
            w.lower() for w in _EN_WORD.findall(text)
            if w.lower() not in _STOPWORDS and len(w) > 1
        ]
        en_counter = Counter(en_words)
        en_keywords = [w for w, _ in en_counter.most_common(topk)]

        # 合并去重（保留顺序，中文优先）
        seen: set[str] = set()
        result: list[str] = []
        for kw in cn_keywords + en_keywords:
            kw_lower = kw.lower()
            if kw_lower not in seen and kw_lower not in _STOPWORDS:
                seen.add(kw_lower)
                result.append(kw)
                if len(result) >= topk:
                    break
        return result

    def extract_from_segments(self, segments: list[str], topk: int = 15) -> list[str]:
        """从多个文本片段提取关键词。"""
        combined = "\n".join(segments)
        return self.extract(combined, topk=topk)
