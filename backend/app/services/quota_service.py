from __future__ import annotations

from datetime import date
from pathlib import Path

from fastapi import HTTPException, status

from app.core.config import settings
from app.db.database import db
from app.services.system_config_service import system_config_service


class QuotaService:
    async def user_usage(self, user_id: int) -> dict:
        note_row = await db.fetchone("SELECT COUNT(*) AS c FROM notes WHERE user_id = ?", (user_id,))
        doc_row = await db.fetchone("SELECT COUNT(*) AS c, COALESCE(SUM(file_size), 0) AS bytes FROM documents WHERE user_id = ?", (user_id,))
        user_dir = Path(settings.upload_dir) / f"user_{user_id}"
        disk_bytes = 0
        if user_dir.exists():
            for file in user_dir.rglob("*"):
                if file.is_file():
                    disk_bytes += file.stat().st_size
        today = date.today().isoformat()
        ai_row = await db.fetchone(
            "SELECT request_count FROM ai_usage_daily WHERE user_id = ? AND usage_date = ?", (user_id, today)
        )
        return {
            "note_count": int(note_row["c"] if note_row else 0),
            "document_count": int(doc_row["c"] if doc_row else 0),
            "storage_bytes": max(int(doc_row["bytes"] if doc_row else 0), disk_bytes),
            "ai_requests_today": int(ai_row["request_count"] if ai_row else 0),
        }

    async def assert_can_create_note(self, user: dict) -> None:
        usage = await self.user_usage(user["id"])
        if usage["note_count"] >= int(user.get("note_quota") or 0):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="笔记数量已达到当前账号配额")

    async def assert_can_upload(self, user: dict, incoming_bytes: int) -> None:
        max_file_mb = await system_config_service.get_int("max_upload_file_mb", settings.max_upload_file_mb)
        if incoming_bytes > max_file_mb * 1024 * 1024:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=f"单文件不能超过 {max_file_mb} MB")
        usage = await self.user_usage(user["id"])
        if usage["document_count"] >= int(user.get("document_quota") or 0):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="文档数量已达到当前账号配额")
        quota_bytes = int(user.get("storage_quota_mb") or 0) * 1024 * 1024
        if usage["storage_bytes"] + incoming_bytes > quota_bytes:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="用户空间不足，请联系管理员扩容")

    async def assert_and_record_ai_usage(self, user: dict) -> None:
        if user.get("role") == "admin":
            return
        today = date.today().isoformat()
        row = await db.fetchone(
            "SELECT request_count FROM ai_usage_daily WHERE user_id = ? AND usage_date = ?", (user["id"], today)
        )
        current = int(row["request_count"] if row else 0)
        quota = int(user.get("ai_daily_quota") or 0)
        if quota >= 0 and current >= quota:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="今日 AI 调用次数已达到配额")
        if row:
            await db.execute(
                "UPDATE ai_usage_daily SET request_count = request_count + 1, updated_at = datetime('now') WHERE user_id = ? AND usage_date = ?",
                (user["id"], today),
            )
        else:
            await db.execute(
                "INSERT INTO ai_usage_daily(user_id, usage_date, request_count) VALUES(?, ?, 1)",
                (user["id"], today),
            )


quota_service = QuotaService()
