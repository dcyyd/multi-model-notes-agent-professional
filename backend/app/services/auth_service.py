from __future__ import annotations

from fastapi import HTTPException, status

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.database import db
from app.models.schemas import TokenOut, UserLogin, UserOut, UserPreferenceUpdate, UserRegister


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


USER_SELECT = """
SELECT id, username, email, role, status, storage_quota_mb, note_quota, document_quota,
       ai_daily_quota, preferred_language, theme, created_at, last_login_at
FROM users
"""


class AuthService:
    async def register(self, payload: UserRegister) -> TokenOut:
        exists = await db.fetchone(
            "SELECT id FROM users WHERE username = ? OR email = ?", (payload.username, payload.email)
        )
        if exists:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户名或邮箱已存在")
        password_hash = hash_password(payload.password)
        user_id = await db.execute(
            """
            INSERT INTO users(username, email, password_hash, role, status, storage_quota_mb, note_quota, document_quota, ai_daily_quota)
            VALUES(?, ?, ?, 'user', 'active', ?, ?, ?, ?)
            """,
            (
                payload.username,
                payload.email,
                password_hash,
                settings.default_user_storage_mb,
                settings.default_user_note_quota,
                settings.default_user_document_quota,
                settings.default_user_ai_daily_quota,
            ),
        )
        row = await db.fetchone(f"{USER_SELECT} WHERE id = ?", (user_id,))
        user = _user_out(row)
        token = create_access_token(str(user.id), {"username": user.username, "role": user.role})
        return TokenOut(access_token=token, user=user)

    async def login(self, payload: UserLogin) -> TokenOut:
        row = await db.fetchone(
            "SELECT * FROM users WHERE username = ? OR email = ?",
            (payload.username_or_email, payload.username_or_email),
        )
        if not row or not verify_password(payload.password, row["password_hash"]):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="账号或密码错误")
        if row["status"] != "active":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号已被禁用，请联系管理员")
        await db.execute("UPDATE users SET last_login_at = datetime('now') WHERE id = ?", (row["id"],))
        fresh = await db.fetchone(f"{USER_SELECT} WHERE id = ?", (row["id"],))
        user = _user_out(fresh)
        token = create_access_token(str(user.id), {"username": user.username, "role": user.role})
        return TokenOut(access_token=token, user=user)

    async def me(self, user_id: int) -> UserOut:
        row = await db.fetchone(f"{USER_SELECT} WHERE id = ?", (user_id,))
        return _user_out(row)

    async def update_preferences(self, user_id: int, payload: UserPreferenceUpdate) -> UserOut:
        data = payload.model_dump(exclude_unset=True)
        if data:
            assignments = ", ".join(f"{key} = ?" for key in data)
            await db.execute(f"UPDATE users SET {assignments} WHERE id = ?", tuple(data.values()) + (user_id,))
        return await self.me(user_id)


auth_service = AuthService()
