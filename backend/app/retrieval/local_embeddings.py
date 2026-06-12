from __future__ import annotations

import hashlib
import math
import re
from collections import Counter

from langchain_core.embeddings import Embeddings

from app.core.config import settings


class LocalHashEmbeddings(Embeddings):
    """
    纯本地向量化模型：字符 n-gram + hashing trick。
    优点：无需下载模型、无需独立服务、无需云端 API，适合毕设演示和离线运行。
    后续商业化可替换为 sentence-transformers，本接口保持兼容。
    """

    def __init__(self, dim: int | None = None) -> None:
        self.dim = dim or settings.local_embedding_dim

    def _tokens(self, text: str) -> list[str]:
        normalized = re.sub(r"\s+", "", text.lower())
        tokens: list[str] = []
        for n in (1, 2, 3):
            for i in range(max(0, len(normalized) - n + 1)):
                tokens.append(normalized[i : i + n])
        words = re.findall(r"[a-zA-Z0-9_]+", text.lower())
        tokens.extend(words)
        return tokens or ["empty"]

    def _hash(self, token: str) -> int:
        digest = hashlib.md5(token.encode("utf-8")).hexdigest()
        return int(digest[:8], 16)

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dim
        counts = Counter(self._tokens(text))
        for token, count in counts.items():
            h = self._hash(token)
            idx = h % self.dim
            sign = 1.0 if (h >> 1) % 2 == 0 else -1.0
            vector[idx] += sign * (1.0 + math.log(count))
        norm = math.sqrt(sum(v * v for v in vector)) or 1.0
        return [v / norm for v in vector]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


local_embeddings = LocalHashEmbeddings()
