from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.response import ok
from app.deps import get_current_user
from app.models.schemas import UserLogin, UserPreferenceUpdate, UserRegister
from app.services.auth_service import auth_service
from app.services.quota_service import quota_service

router = APIRouter(tags=["auth"])


@router.post("/register")
async def register(payload: UserRegister):
    token = await auth_service.register(payload)
    return ok(token.model_dump())


@router.post("/login")
async def login(payload: UserLogin):
    token = await auth_service.login(payload)
    return ok(token.model_dump())


@router.get("/me")
async def me(user=Depends(get_current_user)):
    current = await auth_service.me(user["id"])
    data = current.model_dump()
    data["usage"] = await quota_service.user_usage(user["id"])
    return ok(data)


@router.put("/preferences")
async def update_preferences(payload: UserPreferenceUpdate, user=Depends(get_current_user)):
    current = await auth_service.update_preferences(user["id"], payload)
    return ok(current.model_dump())
