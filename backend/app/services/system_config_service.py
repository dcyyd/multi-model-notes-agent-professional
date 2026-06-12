from __future__ import annotations

from typing import Any

from app.core.config import settings
from app.db.database import db


DEFAULT_CONFIGS: list[dict[str, Any]] = [
    {"key": "app_name", "value": settings.app_name, "category": "basic", "label": "项目名称", "is_public": 1},
    {"key": "app_version", "value": settings.app_version, "category": "basic", "label": "项目版本", "is_public": 1},
    {"key": "app_description", "value": settings.app_description, "category": "basic", "label": "项目描述", "is_public": 1},
    {"key": "env", "value": settings.env, "category": "basic", "label": "运行环境", "is_public": 1, "editable": 0},
    {"key": "api_prefix", "value": settings.api_prefix, "category": "backend", "label": "API 前缀", "is_public": 1, "editable": 0},
    {"key": "chroma_collection", "value": settings.chroma_collection, "category": "rag", "label": "Chroma 集合名"},
    {"key": "default_top_k", "value": str(settings.default_top_k), "value_type": "int", "category": "rag", "label": "默认检索 Top-K"},
    {"key": "chunk_size", "value": str(settings.chunk_size), "value_type": "int", "category": "rag", "label": "切片长度"},
    {"key": "chunk_overlap", "value": str(settings.chunk_overlap), "value_type": "int", "category": "rag", "label": "切片重叠"},
    {"key": "local_embedding_dim", "value": str(settings.local_embedding_dim), "value_type": "int", "category": "rag", "label": "本地向量维度", "editable": 0},
    {"key": "qwen_base_url", "value": settings.qwen_base_url, "category": "ai", "label": "通义千问 Base URL"},
    {"key": "qwen_chat_model", "value": settings.qwen_chat_model, "category": "ai", "label": "通义千问模型"},
    {"key": "qwen_api_key", "value": settings.qwen_api_key, "category": "ai", "label": "通义千问 API Key", "is_secret": 1},
    {"key": "deepseek_base_url", "value": settings.deepseek_base_url, "category": "ai", "label": "DeepSeek Base URL"},
    {"key": "deepseek_chat_model", "value": settings.deepseek_chat_model, "category": "ai", "label": "DeepSeek 模型"},
    {"key": "deepseek_api_key", "value": settings.deepseek_api_key, "category": "ai", "label": "DeepSeek API Key", "is_secret": 1},
    {"key": "default_user_storage_mb", "value": str(settings.default_user_storage_mb), "value_type": "int", "category": "quota", "label": "默认空间 MB"},
    {"key": "default_user_note_quota", "value": str(settings.default_user_note_quota), "value_type": "int", "category": "quota", "label": "默认笔记数"},
    {"key": "default_user_document_quota", "value": str(settings.default_user_document_quota), "value_type": "int", "category": "quota", "label": "默认文档数"},
    {"key": "default_user_ai_daily_quota", "value": str(settings.default_user_ai_daily_quota), "value_type": "int", "category": "quota", "label": "每日 AI 请求数"},
    {"key": "max_upload_file_mb", "value": str(settings.max_upload_file_mb), "value_type": "int", "category": "quota", "label": "单文件上传上限 MB"},
    {"key": "supported_languages", "value": settings.supported_languages, "category": "ui", "label": "支持语言", "is_public": 1},
    {"key": "supported_themes", "value": settings.supported_themes, "category": "ui", "label": "支持主题", "is_public": 1},
]


def _mask_value(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return "******"
    return f"{value[:4]}******{value[-4:]}"


class SystemConfigService:
    async def bootstrap(self) -> None:
        for item in DEFAULT_CONFIGS:
            # 先检查是否存在
            existing = await db.fetchone("SELECT * FROM system_configs WHERE key = ?", (item["key"],))
            if existing:
                # 如果存在，更新值（仅更新非编辑状态的配置，确保从 .env 同步）
                if int(existing["editable"]) == 0:
                    await db.execute(
                        """
                        UPDATE system_configs 
                        SET value = ?, updated_at = datetime('now')
                        WHERE key = ?
                        """,
                        (item.get("value", ""), item["key"]),
                    )
            else:
                # 不存在则插入
                await db.execute(
                    """
                    INSERT INTO system_configs
                    (key, value, value_type, category, label, description, is_secret, is_public, editable)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["key"],
                        item.get("value", ""),
                        item.get("value_type", "string"),
                        item.get("category", "general"),
                        item.get("label", item["key"]),
                        item.get("description", ""),
                        int(item.get("is_secret", 0)),
                        int(item.get("is_public", 0)),
                        int(item.get("editable", 1)),
                    ),
                )

    async def list_configs(self, *, reveal_secret: bool = False) -> list[dict[str, Any]]:
        rows = await db.fetchall("SELECT * FROM system_configs ORDER BY category, key")
        items: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            item["is_secret"] = bool(item["is_secret"])
            item["is_public"] = bool(item["is_public"])
            item["editable"] = bool(item["editable"])
            if item["is_secret"] and not reveal_secret:
                item["value"] = _mask_value(item["value"])
            items.append(item)
        return items

    async def public_info(self) -> dict[str, Any]:
        rows = await db.fetchall("SELECT key, value FROM system_configs WHERE is_public = 1")
        data = {row["key"]: row["value"] for row in rows}
        # 确保基础配置存在
        data.setdefault("app_name", settings.app_name)
        data.setdefault("app_version", settings.app_version)
        data.setdefault("app_description", settings.app_description)
        # 处理语言和主题列表
        supported_langs = data.get("supported_languages", settings.supported_languages)
        data["supported_languages"] = [x.strip() for x in supported_langs.split(",") if x.strip()]
        supported_themes = data.get("supported_themes", settings.supported_themes)
        data["supported_themes"] = [x.strip() for x in supported_themes.split(",") if x.strip()]
        return data

    async def get_value(self, key: str, fallback: str = "") -> str:
        row = await db.fetchone("SELECT value FROM system_configs WHERE key = ?", (key,))
        return row["value"] if row else fallback

    async def get_int(self, key: str, fallback: int) -> int:
        value = await self.get_value(key, str(fallback))
        try:
            return int(value)
        except ValueError:
            return fallback

    async def update_config(self, key: str, value: str, actor_user_id: int) -> dict[str, Any]:
        row = await db.fetchone("SELECT * FROM system_configs WHERE key = ?", (key,))
        if not row:
            raise ValueError("配置不存在")
        if int(row["editable"]) != 1:
            raise PermissionError("该配置不可在线修改")
        await db.execute(
            "UPDATE system_configs SET value = ?, updated_at = datetime('now') WHERE key = ?",
            (value, key),
        )
        await db.execute(
            "INSERT INTO audit_logs(actor_user_id, action, target_type, target_id, detail) VALUES(?, ?, ?, ?, ?)",
            (actor_user_id, "system_config.update", "system_config", key, "update runtime config"),
        )
        return dict(await db.fetchone("SELECT * FROM system_configs WHERE key = ?", (key,)))

    async def bulk_update(self, items: dict[str, str], actor_user_id: int) -> int:
        count = 0
        for key, value in items.items():
            await self.update_config(key, value, actor_user_id)
            count += 1
        return count


system_config_service = SystemConfigService()
