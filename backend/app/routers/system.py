from __future__ import annotations

from fastapi import APIRouter

from app.core.response import ok
from app.services.system_config_service import system_config_service

router = APIRouter(tags=["system"])


@router.get("/public")
async def public_info():
    return ok(await system_config_service.public_info())
