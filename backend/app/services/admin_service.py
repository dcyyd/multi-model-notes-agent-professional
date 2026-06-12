from __future__ import annotations

from fastapi import HTTPException, status

from app.core.config import settings
from app.core.security import hash_password
from app.db.database import db
from app.models.schemas import AdminUserUpdate, UserOut
from app.services.quota_service import quota_service


def _user_out(row) -> UserOut:
    return UserOut(
        id=row["id"],
        username=row["username"],
        email=row["email"],
        role=row["role"],
        status=row["status"],
        storage_quota_mb=row["storage_quota_mb"],
        note_quota=row["note_quota"],
        document_quota=row["document_quota"],
        ai_daily_quota=row["ai_daily_quota"],
        preferred_language=row["preferred_language"],
        theme=row["theme"],
        created_at=row["created_at"],
        last_login_at=row["last_login_at"] or "",
    )


class AdminService:
    async def bootstrap_admin(self) -> None:
        row = await db.fetchone("SELECT id FROM users WHERE role = 'admin' LIMIT 1")
        if row:
            return
        existing = await db.fetchone("SELECT id FROM users WHERE username = ? OR email = ?", (settings.admin_username, settings.admin_email))
        if existing:
            await db.execute("UPDATE users SET role = 'admin', status = 'active' WHERE id = ?", (existing["id"],))
            return
        await db.execute(
            """
            INSERT INTO users(username, email, password_hash, role, status, storage_quota_mb, note_quota, document_quota, ai_daily_quota)
            VALUES(?, ?, ?, 'admin', 'active', ?, ?, ?, ?)
            """,
            (
                settings.admin_username,
                settings.admin_email,
                hash_password(settings.admin_password),
                max(settings.default_user_storage_mb, 2048),
                max(settings.default_user_note_quota, 1000),
                max(settings.default_user_document_quota, 1000),
                max(settings.default_user_ai_daily_quota, 10000),
            ),
        )

    async def overview(self) -> dict:
        users = await db.fetchone("SELECT COUNT(*) AS c FROM users")
        admins = await db.fetchone("SELECT COUNT(*) AS c FROM users WHERE role = 'admin'")
        disabled = await db.fetchone("SELECT COUNT(*) AS c FROM users WHERE status = 'disabled'")
        notes = await db.fetchone("SELECT COUNT(*) AS c FROM notes")
        docs = await db.fetchone("SELECT COUNT(*) AS c, COALESCE(SUM(file_size), 0) AS bytes FROM documents")
        chunks = await db.fetchone("SELECT COALESCE(SUM(chunk_count), 0) AS c FROM documents")
        ai_today = await db.fetchone("SELECT COALESCE(SUM(request_count), 0) AS c FROM ai_usage_daily WHERE usage_date = date('now')")
        return {
            "users": int(users["c"]),
            "admins": int(admins["c"]),
            "disabled_users": int(disabled["c"]),
            "notes": int(notes["c"]),
            "documents": int(docs["c"]),
            "storage_bytes": int(docs["bytes"]),
            "chunks": int(chunks["c"]),
            "ai_requests_today": int(ai_today["c"]),
        }

    async def list_users(self, keyword: str = "") -> list[dict]:
        if keyword:
            like = f"%{keyword}%"
            rows = await db.fetchall(
                "SELECT * FROM users WHERE username LIKE ? OR email LIKE ? ORDER BY created_at DESC",
                (like, like),
            )
        else:
            rows = await db.fetchall("SELECT * FROM users ORDER BY created_at DESC")
        result: list[dict] = []
        for row in rows:
            item = _user_out(row).model_dump()
            item["usage"] = await quota_service.user_usage(row["id"])
            result.append(item)
        return result

    async def update_user(self, user_id: int, payload: AdminUserUpdate, actor_user_id: int) -> dict:
        row = await db.fetchone("SELECT * FROM users WHERE id = ?", (user_id,))
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        data = payload.model_dump(exclude_unset=True)
        if not data:
            return _user_out(row).model_dump()
        
        # 禁止管理员修改自己的角色
        if user_id == actor_user_id and "role" in data:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能修改自己的角色")
        
        assignments = ", ".join(f"{key} = ?" for key in data)
        await db.execute(f"UPDATE users SET {assignments} WHERE id = ?", tuple(data.values()) + (user_id,))
        await db.execute(
            "INSERT INTO audit_logs(actor_user_id, action, target_type, target_id, detail) VALUES(?, ?, ?, ?, ?)",
            (actor_user_id, "user.update", "user", str(user_id), str(data)),
        )
        new_row = await db.fetchone("SELECT * FROM users WHERE id = ?", (user_id,))
        result = _user_out(new_row).model_dump()
        result["usage"] = await quota_service.user_usage(user_id)
        return result

    async def reset_password(self, user_id: int, password: str, actor_user_id: int) -> None:
        if not await db.fetchone("SELECT id FROM users WHERE id = ?", (user_id,)):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        await db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(password), user_id))
        await db.execute(
            "INSERT INTO audit_logs(actor_user_id, action, target_type, target_id, detail) VALUES(?, ?, ?, ?, ?)",
            (actor_user_id, "user.password_reset", "user", str(user_id), "password reset"),
        )

    async def delete_user(self, user_id: int, actor_user_id: int) -> None:
        if user_id == actor_user_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能删除当前登录管理员")
        await db.execute("DELETE FROM users WHERE id = ?", (user_id,))
        await db.execute(
            "INSERT INTO audit_logs(actor_user_id, action, target_type, target_id, detail) VALUES(?, ?, ?, ?, ?)",
            (actor_user_id, "user.delete", "user", str(user_id), "delete user and cascade data"),
        )

    async def audit_logs(self, limit: int = 50) -> list[dict]:
        rows = await db.fetchall(
            """
            SELECT a.*, u.username AS actor_name
            FROM audit_logs a
            LEFT JOIN users u ON a.actor_user_id = u.id
            ORDER BY a.created_at DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(row) for row in rows]


admin_service = AdminService()
