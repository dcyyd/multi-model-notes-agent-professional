from __future__ import annotations

from fastapi import BackgroundTasks, HTTPException, status

from app.db.database import db
from app.models.schemas import NoteCreate, NoteOut, NoteUpdate
from app.retrieval.chroma_store import chroma_store
from app.retrieval.splitter import split_text
from app.services.quota_service import quota_service
from app.utils.cache import rag_cache


def _note_out(row) -> NoteOut:
    return NoteOut(
        id=row["id"],
        title=row["title"],
        content=row["content"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


class NoteService:
    async def list_notes(self, user_id: int) -> list[NoteOut]:
        rows = await db.fetchall(
            "SELECT id, title, content, created_at, updated_at FROM notes WHERE user_id = ? ORDER BY updated_at DESC",
            (user_id,),
        )
        return [_note_out(row) for row in rows]

    async def create_note(self, user: dict, payload: NoteCreate, background_tasks: BackgroundTasks) -> NoteOut:
        await quota_service.assert_can_create_note(user)
        note_id = await db.execute(
            "INSERT INTO notes(user_id, title, content) VALUES(?, ?, ?)",
            (user["id"], payload.title, payload.content),
        )
        row = await db.fetchone("SELECT * FROM notes WHERE id = ? AND user_id = ?", (note_id, user["id"]))
        background_tasks.add_task(self.index_note, user["id"], note_id)
        return _note_out(row)

    async def update_note(self, user_id: int, note_id: int, payload: NoteUpdate, background_tasks: BackgroundTasks) -> NoteOut:
        row = await db.fetchone("SELECT * FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id))
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="笔记不存在")
        title = payload.title if payload.title is not None else row["title"]
        content = payload.content if payload.content is not None else row["content"]
        await db.execute(
            "UPDATE notes SET title = ?, content = ?, updated_at = datetime('now') WHERE id = ? AND user_id = ?",
            (title, content, note_id, user_id),
        )
        new_row = await db.fetchone("SELECT * FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id))
        background_tasks.add_task(self.index_note, user_id, note_id)
        return _note_out(new_row)

    async def delete_note(self, user_id: int, note_id: int) -> None:
        await db.execute("DELETE FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id))
        await chroma_store.delete_source(user_id=user_id, source_type="note", source_id=note_id)
        rag_cache.clear_prefix(f"rag:{user_id}:")
        rag_cache.clear_prefix(f"rag:v2:{user_id}:")

    async def index_note(self, user_id: int, note_id: int) -> None:
        row = await db.fetchone("SELECT * FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id))
        if not row:
            return
        chunks = split_text(f"# {row['title']}\n\n{row['content']}")
        await chroma_store.add_texts(
            user_id=user_id,
            source_type="note",
            source_id=note_id,
            title=row["title"],
            texts=chunks,
        )
        rag_cache.clear_prefix(f"rag:{user_id}:")
        rag_cache.clear_prefix(f"rag:v2:{user_id}:")


note_service = NoteService()
