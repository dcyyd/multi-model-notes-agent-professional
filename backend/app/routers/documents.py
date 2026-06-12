from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile

from app.core.response import ok
from app.deps import get_current_user
from app.services.document_service import document_service

router = APIRouter(tags=["documents"])


@router.get("")
async def list_documents(user=Depends(get_current_user)):
    docs = await document_service.list_documents(user["id"])
    return ok([doc.model_dump() for doc in docs])


@router.post("/upload")
async def upload_document(background_tasks: BackgroundTasks, file: UploadFile = File(...), user=Depends(get_current_user)):
    doc = await document_service.upload(user, file, background_tasks)
    return ok(doc.model_dump(), "文件已上传，后台正在解析入库")
