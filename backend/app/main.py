from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.ai.model_client import model_client
from app.core.config import settings
from app.db.database import db
from app.retrieval.chroma_store import chroma_store
from app.routers import admin, ai, auth, chat, documents, health, notes, system
from app.services.admin_service import admin_service
from app.services.system_config_service import system_config_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：初始化本地目录、SQLite、系统配置、管理员账号与嵌入式 Chroma。"""
    Path(settings.storage_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.chroma_dir).mkdir(parents=True, exist_ok=True)
    await db.connect()
    await db.init_schema()
    await system_config_service.bootstrap()
    await admin_service.bootstrap_admin()
    chroma_store.init()
    model_client.init()
    yield
    await db.close()


Path(settings.storage_dir).mkdir(parents=True, exist_ok=True)
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
Path(settings.chroma_dir).mkdir(parents=True, exist_ok=True)

app = FastAPI(title=settings.app_name, version=settings.app_version, description=settings.app_description, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

app.include_router(health.router, prefix=settings.api_prefix)
app.include_router(system.router, prefix=f"{settings.api_prefix}/system")
app.include_router(auth.router, prefix=f"{settings.api_prefix}/auth")
app.include_router(notes.router, prefix=f"{settings.api_prefix}/notes")
app.include_router(documents.router, prefix=f"{settings.api_prefix}/documents")
app.include_router(chat.router, prefix=f"{settings.api_prefix}/chat")
app.include_router(ai.router, prefix=f"{settings.api_prefix}/ai")
app.include_router(admin.router, prefix=f"{settings.api_prefix}/admin")
