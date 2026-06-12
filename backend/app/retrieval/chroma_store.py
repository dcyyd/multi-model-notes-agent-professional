from __future__ import annotations

import asyncio
import hashlib
import math
import re
import uuid
from typing import Any


from app.core.config import settings
from app.retrieval.local_embeddings import local_embeddings


def _keywords(text: str) -> set[str]:
    compact = re.sub(r"\s+", "", text.lower())
    grams = {compact[i : i + n] for n in (2, 3) for i in range(max(0, len(compact) - n + 1))}
    words = set(re.findall(r"[a-zA-Z0-9_]{2,}", text.lower()))
    return {x for x in grams | words if x}


class ChromaStore:
    """嵌入式 Chroma 本地向量库封装，所有数据按 user_id 强隔离。"""

    def __init__(self) -> None:
        self.client: Any | None = None
        self.collection: Any | None = None

    def init(self) -> None:
        import chromadb

        self.client = chromadb.PersistentClient(path=settings.chroma_dir)
        self.collection = self.client.get_or_create_collection(
            name=settings.chroma_collection,
            metadata={"hnsw:space": "cosine"},
        )

    def _collection(self):
        if self.collection is None:
            self.init()
        return self.collection

    async def add_texts(
        self,
        *,
        user_id: int,
        source_type: str,
        source_id: int,
        title: str,
        texts: list[str],
    ) -> int:
        if not texts:
            return 0
        await self.delete_source(user_id=user_id, source_type=source_type, source_id=source_id)
        return await asyncio.to_thread(self._add_texts_sync, user_id, source_type, source_id, title, texts)

    def _add_texts_sync(self, user_id: int, source_type: str, source_id: int, title: str, texts: list[str]) -> int:
        collection = self._collection()
        embeddings = local_embeddings.embed_documents(texts)
        ids: list[str] = []
        metadatas: list[dict[str, Any]] = []
        for idx, text in enumerate(texts):
            digest = hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]
            ids.append(f"u{user_id}-{source_type}-{source_id}-{idx}-{digest}-{uuid.uuid4().hex[:8]}")
            metadatas.append(
                {
                    "user_id": str(user_id),
                    "source_type": source_type,
                    "source_id": str(source_id),
                    "title": title,
                    "chunk_index": idx,
                    "content_hash": digest,
                    "length": len(text),
                }
            )
        collection.add(ids=ids, documents=texts, metadatas=metadatas, embeddings=embeddings)
        return len(texts)

    async def delete_source(self, *, user_id: int, source_type: str, source_id: int) -> None:
        await asyncio.to_thread(self._delete_source_sync, user_id, source_type, source_id)

    def _delete_source_sync(self, user_id: int, source_type: str, source_id: int) -> None:
        collection = self._collection()
        try:
            collection.delete(
                where={
                    "$and": [
                        {"user_id": str(user_id)},
                        {"source_type": source_type},
                        {"source_id": str(source_id)},
                    ]
                }
            )
        except Exception:
            pass

    async def query(self, *, user_id: int, query: str, top_k: int) -> list[dict[str, Any]]:
        return await asyncio.to_thread(self._query_sync, user_id, query, top_k)

    def _query_sync(self, user_id: int, query: str, top_k: int) -> list[dict[str, Any]]:
        collection = self._collection()
        embedding = local_embeddings.embed_query(query)
        fetch_k = max(top_k * 4, top_k, 8)
        try:
            result = collection.query(
                query_embeddings=[embedding],
                n_results=fetch_k,
                where={"user_id": str(user_id)},
                include=["documents", "metadatas", "distances"],
            )
        except Exception:
            return []
        docs = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        query_terms = _keywords(query)
        items: list[dict[str, Any]] = []
        for doc, metadata, distance in zip(docs, metadatas, distances):
            vector_score = max(0.0, 1 - float(distance))
            doc_terms = _keywords(doc + " " + str((metadata or {}).get("title", "")))
            lexical_score = 0.0
            if query_terms and doc_terms:
                lexical_score = len(query_terms & doc_terms) / math.sqrt(len(query_terms) * len(doc_terms))
            final_score = round(vector_score * 0.72 + lexical_score * 0.28, 6)
            items.append(
                {
                    "content": doc,
                    "metadata": metadata or {},
                    "score": final_score,
                    "vector_score": round(vector_score, 6),
                    "lexical_score": round(lexical_score, 6),
                }
            )
        items.sort(key=lambda x: x["score"], reverse=True)
        return items[:top_k]


chroma_store = ChromaStore()
