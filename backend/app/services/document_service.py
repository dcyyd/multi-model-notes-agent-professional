from __future__ import annotations

import asyncio
import shutil
import uuid
from pathlib import Path

from fastapi import BackgroundTasks, HTTPException, UploadFile, status

from app.core.config import settings
from app.db.database import db
from app.models.schemas import DocumentOut
from app.retrieval.chroma_store import chroma_store
from app.retrieval.splitter import split_text
from app.services.quota_service import quota_service
from app.utils.cache import rag_cache
from app.utils.file_parser import parse_text_file

ALLOWED_SUFFIXES = {".pdf", ".docx", ".doc", ".md", ".markdown", ".txt"}


def _doc_out(row) -> DocumentOut:
    return DocumentOut(
        id=row["id"],
        filename=row["filename"],
        file_type=row["file_type"],
        status=row["status"],
        chunk_count=row["chunk_count"],
        error=row["error"] or "",
        file_size=row["file_size"] if "file_size" in row.keys() else 0,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


class DocumentService:
    async def list_documents(self, user_id: int) -> list[DocumentOut]:
        rows = await db.fetchall(
            "SELECT * FROM documents WHERE user_id = ? ORDER BY created_at DESC", (user_id,)
        )
        return [_doc_out(row) for row in rows]

    async def upload(self, user: dict, file: UploadFile, background_tasks: BackgroundTasks) -> DocumentOut:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="仅支持 PDF/Word/Markdown/TXT")

        user_dir = Path(settings.upload_dir) / f"user_{user['id']}"
        user_dir.mkdir(parents=True, exist_ok=True)
        safe_name = f"{uuid.uuid4().hex}{suffix}"
        file_path = user_dir / safe_name

        with file_path.open("wb") as f:
            shutil.copyfileobj(file.file, f)
        file_size = file_path.stat().st_size
        await quota_service.assert_can_upload(user, file_size)

        doc_id = await db.execute(
            """
            INSERT INTO documents(user_id, filename, file_path, file_type, status, file_size)
            VALUES(?, ?, ?, ?, ?, ?)
            """,
            (user["id"], file.filename or safe_name, file_path.as_posix(), suffix.removeprefix("."), "uploaded", file_size),
        )
        background_tasks.add_task(self.process_document, user["id"], doc_id)
        row = await db.fetchone("SELECT * FROM documents WHERE id = ? AND user_id = ?", (doc_id, user["id"]))
        return _doc_out(row)

    async def process_document(self, user_id: int, doc_id: int) -> None:
        await db.execute(
            "UPDATE documents SET status = ?, updated_at = datetime('now') WHERE id = ? AND user_id = ?",
            ("processing", doc_id, user_id),
        )
        row = await db.fetchone("SELECT * FROM documents WHERE id = ? AND user_id = ?", (doc_id, user_id))
        if not row:
            return
        try:
            text = await asyncio.to_thread(parse_text_file, row["file_path"])
            chunks = split_text(text)
            count = await chroma_store.add_texts(
                user_id=user_id,
                source_type="document",
                source_id=doc_id,
                title=row["filename"],
                texts=chunks,
            )
            await db.execute(
                "UPDATE documents SET status = ?, chunk_count = ?, error = '', updated_at = datetime('now') WHERE id = ? AND user_id = ?",
                ("indexed", count, doc_id, user_id),
            )
            rag_cache.clear_prefix(f"rag:{user_id}:")
            rag_cache.clear_prefix(f"rag:v2:{user_id}:")
        except Exception as exc:
            await db.execute(
                "UPDATE documents SET status = ?, error = ?, updated_at = datetime('now') WHERE id = ? AND user_id = ?",
                ("failed", str(exc), doc_id, user_id),
            )


_document_service_singleton = DocumentService()
document_service = _document_service_singleton
