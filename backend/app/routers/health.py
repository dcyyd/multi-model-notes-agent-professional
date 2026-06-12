from __future__ import annotations

from fastapi import APIRouter

from app.core.response import ok

router = APIRouter(tags=["health"])


@router.get("/health")
async def health():
    return ok({"status": "running", "message": "Hello Multi Model Notes Agent"})
