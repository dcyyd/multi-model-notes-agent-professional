from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # 项目基础信息：启动时写入 system_configs，管理员可在后台覆盖展示值。
    app_name: str = "Multi Model Notes Agent"
    app_version: str = "2.0.0"
    app_description: str = "多模型智能协作笔记系统"
    api_prefix: str = "/api"
    env: str = "dev"

    database_url: str = "sqlite:///./data/app.db"
    storage_dir: str = "./data"
    upload_dir: str = "./data/uploads"
    chroma_dir: str = "./data/chroma"
    chroma_collection: str = "private_notes"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    jwt_secret: str = "change-me-to-a-long-random-secret"
    jwt_expire_minutes: int = 60 * 24 * 7

    qwen_api_key: str = ""
    qwen_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    qwen_chat_model: str = "qwen-plus"

    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_chat_model: str = "deepseek-chat"

    default_top_k: int = 5
    chunk_size: int = 800
    chunk_overlap: int = 120
    local_embedding_dim: int = 384
    cache_ttl_seconds: int = 300

    # 管理员与配额默认值。首次启动会自动创建管理员账号。
    admin_username: str = "admin"
    admin_email: str = "admin@example.com"
    admin_password: str = "Admin@123456"
    default_user_storage_mb: int = 512
    default_user_note_quota: int = 200
    default_user_document_quota: int = 100
    default_user_ai_daily_quota: int = 300
    max_upload_file_mb: int = 50
    supported_languages: str = "zh-CN,en-US"
    supported_themes: str = "light,dark,system"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def sqlite_path(self) -> str:
        if self.database_url.startswith("sqlite:///"):
            return self.database_url.replace("sqlite:///", "", 1)
        return self.database_url

    @property
    def language_list(self) -> list[str]:
        return [item.strip() for item in self.supported_languages.split(",") if item.strip()]

    @property
    def theme_list(self) -> list[str]:
        return [item.strip() for item in self.supported_themes.split(",") if item.strip()]


settings = Settings()
