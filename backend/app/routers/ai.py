from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.deps import get_current_user
from app.models.schemas import EditorAIRequest
from app.services.ai_service import ai_service
from app.services.quota_service import quota_service
from app.utils.sse import token_stream_to_sse

router = APIRouter(tags=["ai"])


@router.post("/editor/stream")
async def editor_ai_stream(payload: EditorAIRequest, user=Depends(get_current_user)):
    await quota_service.assert_and_record_ai_usage(user)
    meta, tokens = await ai_service.editor_stream(payload)
    return StreamingResponse(
        token_stream_to_sse(tokens, meta),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
