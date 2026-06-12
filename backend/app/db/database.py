from __future__ import annotations

from pathlib import Path
from typing import Any

import aiosqlite

from app.core.config import settings


class Database:
    def __init__(self) -> None:
        self.conn: aiosqlite.Connection | None = None

    async def connect(self) -> None:
        db_path = Path(settings.sqlite_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = await aiosqlite.connect(db_path.as_posix())
        self.conn.row_factory = aiosqlite.Row
        await self.conn.execute("PRAGMA journal_mode=WAL")
        await self.conn.execute("PRAGMA foreign_keys=ON")
        await self.conn.commit()

    async def close(self) -> None:
        if self.conn:
            await self.conn.close()
            self.conn = None

    def connection(self) -> aiosqlite.Connection:
        if not self.conn:
            raise RuntimeError("Database has not been initialized")
        return self.conn

    async def _columns(self, table: str) -> set[str]:
        rows = await self.fetchall(f"PRAGMA table_info({table})")
        return {row["name"] for row in rows}

    async def _add_column_if_missing(self, table: str, column: str, ddl: str) -> None:
        columns = await self._columns(table)
        if column not in columns:
            await self.connection().execute(f"ALTER TABLE {table} ADD COLUMN {ddl}")

    async def init_schema(self) -> None:
        conn = self.connection()
        await conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_type TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'uploaded',
                chunk_count INTEGER NOT NULL DEFAULT 0,
                error TEXT DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS system_configs (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL DEFAULT '',
                value_type TEXT NOT NULL DEFAULT 'string',
                category TEXT NOT NULL DEFAULT 'general',
                label TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                is_secret INTEGER NOT NULL DEFAULT 0,
                is_public INTEGER NOT NULL DEFAULT 0,
                editable INTEGER NOT NULL DEFAULT 1,
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor_user_id INTEGER,
                action TEXT NOT NULL,
                target_type TEXT NOT NULL DEFAULT '',
                target_id TEXT NOT NULL DEFAULT '',
                detail TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS ai_usage_daily (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                usage_date TEXT NOT NULL,
                request_count INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE(user_id, usage_date),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_notes_user_id ON notes(user_id);
            CREATE INDEX IF NOT EXISTS idx_documents_user_id ON documents(user_id);
            CREATE INDEX IF NOT EXISTS idx_audit_actor ON audit_logs(actor_user_id);
            CREATE INDEX IF NOT EXISTS idx_ai_usage_user_date ON ai_usage_daily(user_id, usage_date);
            """
        )
        await conn.commit()

        await self._add_column_if_missing("users", "role", "role TEXT NOT NULL DEFAULT 'user'")
        await self._add_column_if_missing("users", "status", "status TEXT NOT NULL DEFAULT 'active'")
        await self._add_column_if_missing("users", "storage_quota_mb", f"storage_quota_mb INTEGER NOT NULL DEFAULT {settings.default_user_storage_mb}")
        await self._add_column_if_missing("users", "note_quota", f"note_quota INTEGER NOT NULL DEFAULT {settings.default_user_note_quota}")
        await self._add_column_if_missing("users", "document_quota", f"document_quota INTEGER NOT NULL DEFAULT {settings.default_user_document_quota}")
        await self._add_column_if_missing("users", "ai_daily_quota", f"ai_daily_quota INTEGER NOT NULL DEFAULT {settings.default_user_ai_daily_quota}")
        await self._add_column_if_missing("users", "preferred_language", "preferred_language TEXT NOT NULL DEFAULT 'zh-CN'")
        await self._add_column_if_missing("users", "theme", "theme TEXT NOT NULL DEFAULT 'system'")
        await self._add_column_if_missing("users", "last_login_at", "last_login_at TEXT DEFAULT ''")
        await self._add_column_if_missing("documents", "file_size", "file_size INTEGER NOT NULL DEFAULT 0")
        await conn.commit()

    async def fetchone(self, query: str, params: tuple[Any, ...] = ()) -> aiosqlite.Row | None:
        async with self.connection().execute(query, params) as cursor:
            return await cursor.fetchone()

    async def fetchall(self, query: str, params: tuple[Any, ...] = ()) -> list[aiosqlite.Row]:
        async with self.connection().execute(query, params) as cursor:
            return await cursor.fetchall()

    async def execute(self, query: str, params: tuple[Any, ...] = ()) -> int:
        cursor = await self.connection().execute(query, params)
        await self.connection().commit()
        return int(cursor.lastrowid or 0)

    async def execute_many(self, query: str, params: list[tuple[Any, ...]]) -> None:
        await self.connection().executemany(query, params)
        await self.connection().commit()


db = Database()
