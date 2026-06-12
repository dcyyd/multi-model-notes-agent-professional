from __future__ import annotations

from collections.abc import AsyncIterator

from app.ai.model_client import model_client
from app.ai.model_router import model_router
from app.ai.prompts import editor_prompt
from app.models.schemas import EditorAIRequest


class AIService:
    async def editor_stream(self, payload: EditorAIRequest) -> tuple[dict, AsyncIterator[str]]:
        base_text = payload.selected_text or payload.content
        decision = model_router.route(task_type=payload.task, text=base_text, manual_model=payload.model)
        messages = editor_prompt(payload.task, payload.content, payload.selected_text, payload.target_language)
        meta = {"provider": decision.model_provider, "reason": decision.reason, "task": payload.task}
        return meta, model_client.stream(decision.model_provider, messages, temperature=0.35)


ai_service = AIService()
