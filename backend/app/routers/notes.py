from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends

from app.core.response import ok
from app.deps import get_current_user
from app.models.schemas import NoteCreate, NoteUpdate
from app.services.note_service import note_service
from app.services.quota_service import quota_service

router = APIRouter(tags=["notes"])


@router.get("")
async def list_notes(user=Depends(get_current_user)):
    notes = await note_service.list_notes(user["id"])
    return ok([note.model_dump() for note in notes])


@router.post("")
async def create_note(payload: NoteCreate, background_tasks: BackgroundTasks, user=Depends(get_current_user)):
    note = await note_service.create_note(user, payload, background_tasks)
    return ok(note.model_dump())


@router.put("/{note_id}")
async def update_note(note_id: int, payload: NoteUpdate, background_tasks: BackgroundTasks, user=Depends(get_current_user)):
    note = await note_service.update_note(user["id"], note_id, payload, background_tasks)
    return ok(note.model_dump())


@router.delete("/{note_id}")
async def delete_note(note_id: int, user=Depends(get_current_user)):
    await note_service.delete_note(user["id"], note_id)
    return ok(True)


@router.get("/usage/summary")
async def usage_summary(user=Depends(get_current_user)):
    usage = await quota_service.user_usage(user["id"])
    return ok({"usage": usage, "quota": {
        "storage_quota_mb": user["storage_quota_mb"],
        "note_quota": user["note_quota"],
        "document_quota": user["document_quota"],
        "ai_daily_quota": user["ai_daily_quota"],
    }})
