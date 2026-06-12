from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.deps import get_current_user
from app.models.schemas import ChatRequest
from app.services.quota_service import quota_service
from app.services.rag_service import rag_service
from app.utils.sse import token_stream_to_sse

router = APIRouter(tags=["chat"])


@router.post("/rag/stream")
async def rag_chat_stream(payload: ChatRequest, user=Depends(get_current_user)):
    await quota_service.assert_and_record_ai_usage(user)
    meta, tokens = await rag_service.answer_stream(
        user_id=user["id"], question=payload.question, model=payload.model, top_k=payload.top_k
    )
    return StreamingResponse(
        token_stream_to_sse(tokens, meta),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
