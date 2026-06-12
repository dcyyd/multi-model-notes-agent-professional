from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.response import ok
from app.deps import require_admin
from app.models.schemas import AdminPasswordReset, AdminUserUpdate, SystemConfigBulkUpdate, SystemConfigUpdate
from app.services.admin_service import admin_service
from app.services.system_config_service import system_config_service

router = APIRouter(tags=["admin"])


@router.get("/overview")
async def overview(admin=Depends(require_admin)):
    return ok(await admin_service.overview())


@router.get("/users")
async def list_users(keyword: str = Query(default=""), admin=Depends(require_admin)):
    return ok(await admin_service.list_users(keyword))


@router.put("/users/{user_id}")
async def update_user(user_id: int, payload: AdminUserUpdate, admin=Depends(require_admin)):
    return ok(await admin_service.update_user(user_id, payload, admin["id"]))


@router.post("/users/{user_id}/reset-password")
async def reset_password(user_id: int, payload: AdminPasswordReset, admin=Depends(require_admin)):
    await admin_service.reset_password(user_id, payload.password, admin["id"])
    return ok(True)


@router.delete("/users/{user_id}")
async def delete_user(user_id: int, admin=Depends(require_admin)):
    await admin_service.delete_user(user_id, admin["id"])
    return ok(True)


@router.get("/configs")
async def list_configs(reveal_secret: bool = False, admin=Depends(require_admin)):
    return ok(await system_config_service.list_configs(reveal_secret=reveal_secret))


@router.put("/configs/{key}")
async def update_config(key: str, payload: SystemConfigUpdate, admin=Depends(require_admin)):
    try:
        item = await system_config_service.update_config(key, payload.value, admin["id"])
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return ok(item)


@router.put("/configs")
async def bulk_update(payload: SystemConfigBulkUpdate, admin=Depends(require_admin)):
    try:
        count = await system_config_service.bulk_update(payload.items, admin["id"])
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return ok({"updated": count})


@router.get("/audit-logs")
async def audit_logs(limit: int = Query(default=50, ge=1, le=200), admin=Depends(require_admin)):
    return ok(await admin_service.audit_logs(limit))
