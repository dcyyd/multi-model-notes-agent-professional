from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any


def sse_event(event: str, data: Any) -> str:
    """原生 SSE 格式。前端按 event/data 解析即可实现打字机效果。"""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def token_stream_to_sse(tokens: AsyncIterator[str], meta: dict[str, Any] | None = None) -> AsyncIterator[str]:
    if meta:
        yield sse_event("meta", meta)
    try:
        async for token in tokens:
            if token:
                yield sse_event("token", {"token": token})
        yield sse_event("done", {"ok": True})
    except Exception as exc:  # 保证 SSE 错误也以事件形式返回
        yield sse_event("error", {"message": str(exc)})
