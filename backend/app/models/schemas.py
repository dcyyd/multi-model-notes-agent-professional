from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    username: str = Field(min_length=2, max_length=32)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class UserLogin(BaseModel):
    username_or_email: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    role: str = "user"
    status: str = "active"
    storage_quota_mb: int = 512
    note_quota: int = 200
    document_quota: int = 100
    ai_daily_quota: int = 300
    preferred_language: str = "zh-CN"
    theme: str = "system"
    created_at: str
    last_login_at: str | None = ""


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class NoteCreate(BaseModel):
    title: str = Field(default="未命名笔记", max_length=200)
    content: str = ""


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    content: str | None = None


class NoteOut(BaseModel):
    id: int
    title: str
    content: str
    created_at: str
    updated_at: str


class DocumentOut(BaseModel):
    id: int
    filename: str
    file_type: str
    status: str
    chunk_count: int
    error: str
    file_size: int = 0
    created_at: str
    updated_at: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)
    model: str = Field(default="auto", description="auto/qwen/deepseek")
    top_k: int | None = None


class EditorAIRequest(BaseModel):
    task: str = Field(description="polish/continue/summarize/translate")
    content: str
    selected_text: str = ""
    target_language: str = "中文"
    model: str = "auto"


class AdminUserUpdate(BaseModel):
    role: str | None = Field(default=None, pattern="^(admin|user)$")
    status: str | None = Field(default=None, pattern="^(active|disabled)$")
    storage_quota_mb: int | None = Field(default=None, ge=1, le=102400)
    note_quota: int | None = Field(default=None, ge=1, le=100000)
    document_quota: int | None = Field(default=None, ge=1, le=100000)
    ai_daily_quota: int | None = Field(default=None, ge=0, le=100000)
    preferred_language: str | None = None
    theme: str | None = Field(default=None, pattern="^(light|dark|system)$")


class AdminPasswordReset(BaseModel):
    password: str = Field(min_length=6, max_length=128)


class SystemConfigOut(BaseModel):
    key: str
    value: str
    value_type: str
    category: str
    label: str
    description: str
    is_secret: bool
    is_public: bool
    editable: bool
    updated_at: str


class SystemConfigUpdate(BaseModel):
    value: str


class SystemConfigBulkUpdate(BaseModel):
    items: dict[str, str]


class UserPreferenceUpdate(BaseModel):
    preferred_language: str | None = None
    theme: str | None = Field(default=None, pattern="^(light|dark|system)$")
