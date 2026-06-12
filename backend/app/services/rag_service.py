from __future__ import annotations

from collections.abc import AsyncIterator

from app.ai.model_client import model_client
from app.ai.model_router import model_router
from app.ai.prompts import rag_messages
from app.core.config import settings
from app.retrieval.chroma_store import chroma_store
from app.services.system_config_service import system_config_service
from app.utils.cache import rag_cache


class RagService:
    async def retrieve(self, *, user_id: int, query: str, top_k: int | None = None) -> list[dict]:
        k = top_k or await system_config_service.get_int("default_top_k", settings.default_top_k)
        cache_key = f"rag:v2:{user_id}:{k}:{query}"
        cached = rag_cache.get(cache_key)
        if cached is not None:
            return cached
        results = await chroma_store.query(user_id=user_id, query=query, top_k=k)
        # 低分片段仍保留少量，避免本地 Hash embedding 对短问题召回不足。
        filtered = [item for item in results if float(item.get("score", 0)) >= 0.02]
        final = filtered or results[: min(3, len(results))]
        rag_cache.set(cache_key, final)
        return final

    async def answer_stream(
        self, *, user_id: int, question: str, model: str = "auto", top_k: int | None = None
    ) -> tuple[dict, AsyncIterator[str]]:
        contexts = await self.retrieve(user_id=user_id, query=question, top_k=top_k)
        decision = model_router.route(task_type="rag", text=question, manual_model=model)
        messages = rag_messages(question, contexts)
        meta = {
            "provider": decision.model_provider,
            "reason": decision.reason,
            "algorithm": "hybrid-vector-lexical-rerank",
            "sources": [
                {
                    "title": item.get("metadata", {}).get("title", "未知来源"),
                    "source_type": item.get("metadata", {}).get("source_type", ""),
                    "score": round(float(item.get("score", 0)), 4),
                    "vector_score": item.get("vector_score", 0),
                    "lexical_score": item.get("lexical_score", 0),
                    "preview": item.get("content", "")[:180],
                }
                for item in contexts
            ],
        }
        return meta, model_client.stream(decision.model_provider, messages, temperature=0.2)


rag_service = RagService()
