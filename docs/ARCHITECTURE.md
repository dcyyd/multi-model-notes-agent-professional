# 系统架构文档

> Multi Model Notes Agent · 架构总览
>
> 文档版本：v2.0
> 最后更新：2026-06-12
> 适用代码版本：`app_version = "2.0.0"`

本文档采用 [C4 模型](https://c4model.com/) 描述系统的**上下文、容器、组件**三层架构，并梳理模块依赖、数据流、扩展点与安全边界，帮助开发人员快速建立全局认知。

---

## 1. 架构目标与设计原则

| 设计原则 | 说明 |
|---------|------|
| **零外部服务依赖** | 不依赖 Docker / Redis / Elasticsearch / Qdrant 等独立服务，仅使用 `pip` 与 `npm` 即可完成本地构建与启动 |
| **强用户隔离** | Chroma 向量库以 `user_id` 为命名空间；SQLite 表通过 `user_id` 外键级联；磁盘文件按 `user_{id}` 目录拆分 |
| **配置中心化** | 所有可变参数（模型 Key、Top-K、切片大小、配额上限）均存储于 `system_configs` 表，管理员可在线热更新 |
| **流式优先** | 所有 AI 调用通过 SSE 协议推送，前端逐字渲染以降低感知延迟 |
| **可降级运行** | 未配置 API Key 时自动降级为本地打字机演示模式，保证零配置即可演示完整功能链路 |
| **可插拔检索** | 抽象 `Embeddings` 接口，未来可平滑替换为 `sentence-transformers` 等云端向量化方案 |

---

## 2. 系统上下文（C4 Level 1）

```mermaid
C4Context
    title Multi Model Notes Agent - System Context

    Person(user, "终端用户", "记录笔记、上传知识库、调用 RAG 问答")
    Person(admin, "系统管理员", "管理用户、配额、系统配置、API Key")

    System(system, "多模型智能协作笔记系统", "FastAPI + Vue 3 全栈应用")

    System_Ext(qwen, "通义千问 (OpenAI Compatible)", "DashScope / qwen-plus 等模型")
    System_Ext(deepseek, "DeepSeek (OpenAI Compatible)", "deepseek-chat 等模型")

    Rel(user, system, "HTTPS / SSE", "登录、笔记、文档、RAG")
    Rel(admin, system, "管理后台", "用户管理、配置中心、审计")
    Rel(system, qwen, "SSE 流式调用", "Bearer Token")
    Rel(system, deepseek, "SSE 流式调用", "Bearer Token")
```

**系统对外提供两类能力**：

1. **终端用户能力**：注册登录、笔记增删改查、文档上传与入库、基于私有知识库的 RAG 问答、编辑器 AI 助手
2. **管理员能力**：用户 CRUD、用户配额调整、系统配置中心、审计日志查询

---

## 3. 容器视图（C4 Level 2）

```mermaid
C4Container
    title Multi Model Notes Agent - Container View

    Person(client, "浏览器", "Chrome / Edge / Safari")

    Container_Boundary(c1, "Server") {
        Container(backend, "后端服务 (FastAPI)", "Python 3.12 + Uvicorn", "提供 REST API + SSE 流式接口")
        ContainerDb(sqlite, "SQLite (WAL)", "aiosqlite", "用户/笔记/文档/审计/AI 用量/系统配置")
        ContainerDb(chroma, "Chroma (Persistent)", "chromadb >= 0.5", "嵌入式向量库，HNSW 索引，cosine 距离")
        ContainerFs(uploads, "本地文件存储", "data/uploads/user_<id>/*", "用户上传的原始文档")
    }

    Rel(client, backend, "JSON / SSE", "Vite dev server 代理")
    Rel(backend, sqlite, "SQL")
    Rel(backend, chroma, "HTTP / PersistentClient")
    Rel(backend, uploads, "文件读写")
```

**部署形态**：单一进程即可启动完整后端，无外部消息队列、无外部缓存。

---

## 4. 后端模块依赖图（C4 Level 3）

```mermaid
flowchart LR
    subgraph Routers
        r_health[health.py]
        r_system[system.py]
        r_auth[auth.py]
        r_notes[notes.py]
        r_documents[documents.py]
        r_chat[chat.py]
        r_ai[ai.py]
        r_admin[admin.py]
    end

    subgraph Services
        s_auth[auth_service]
        s_note[note_service]
        s_doc[document_service]
        s_rag[rag_service]
        s_ai[ai_service]
        s_quota[quota_service]
        s_admin[admin_service]
        s_cfg[system_config_service]
    end

    subgraph AI
        a_router[model_router]
        a_client[model_client]
        a_prompts[prompts]
    end

    subgraph Retrieval
        rt_chroma[chroma_store]
        rt_emb[local_embeddings]
        rt_split[splitter]
    end

    subgraph Core
        c_config[core.config]
        c_resp[core.response]
        c_sec[core.security]
        c_db[db.database]
        c_deps[deps.py]
    end

    subgraph Utils
        u_cache[utils.cache]
        u_parse[utils.file_parser]
        u_sse[utils.sse]
        u_text[utils.text]
    end

    r_auth --> s_auth
    r_notes --> s_note
    r_notes --> s_quota
    r_documents --> s_doc
    r_chat --> s_rag
    r_chat --> s_quota
    r_chat --> u_sse
    r_ai --> s_ai
    r_ai --> s_quota
    r_admin --> s_admin
    r_admin --> s_cfg

    s_auth --> c_sec
    s_auth --> c_db
    s_note --> c_db
    s_note --> rt_chroma
    s_note --> rt_split
    s_note --> u_cache
    s_doc --> c_db
    s_doc --> rt_chroma
    s_doc --> rt_split
    s_doc --> u_parse
    s_doc --> u_cache
    s_rag --> a_client
    s_rag --> a_router
    s_rag --> rt_chroma
    s_rag --> s_cfg
    s_rag --> u_cache
    s_ai --> a_client
    s_ai --> a_router
    s_ai --> a_prompts
    s_quota --> c_db
    s_quota --> s_cfg
    s_admin --> c_db
    s_admin --> s_quota
    s_cfg --> c_db

    a_client --> s_cfg
    a_client -.HTTP.-> External[(LLM Gateway)]

    rt_chroma --> rt_emb

    r_notes & r_documents & r_chat & r_ai & r_admin --> c_deps
    c_deps --> c_sec
    c_deps --> c_db
```

---

## 5. 后端模块清单

| 模块路径 | 职责 | 关键导出 |
|---------|------|---------|
| `app/main.py` | FastAPI 应用入口、CORS、静态文件、生命周期 | `app`, `lifespan` |
| `app/core/config.py` | Pydantic Settings 配置中心 | `settings` |
| `app/core/response.py` | 统一响应封装 `{success, message, data}` | `ok()`, `fail()` |
| `app/core/security.py` | PBKDF2 密码哈希、HS256 JWT | `hash_password`, `create_access_token`, `decode_access_token` |
| `app/db/database.py` | aiosqlite 连接、Schema 初始化、列迁移 | `db`, `Database` |
| `app/deps.py` | `get_current_user`、`require_admin` 依赖 | — |
| `app/models/schemas.py` | Pydantic 请求/响应模型 | `UserRegister`, `NoteOut`, `ChatRequest` 等 16 个 |
| `app/routers/auth.py` | 注册、登录、`/me`、偏好更新 | 4 个端点 |
| `app/routers/notes.py` | 笔记 CRUD、用量统计 | 5 个端点 |
| `app/routers/documents.py` | 文档列表、上传 | 2 个端点 |
| `app/routers/chat.py` | RAG 流式问答 | 1 个 SSE 端点 |
| `app/routers/ai.py` | 编辑器 AI 助手 | 1 个 SSE 端点 |
| `app/routers/admin.py` | 用户管理、配置中心、审计日志 | 9 个端点 |
| `app/routers/system.py` | 公开信息（应用名/版本/支持语言/主题） | 1 个端点 |
| `app/routers/health.py` | 健康检查 | 1 个端点 |
| `app/services/auth_service.py` | 注册/登录/偏好/用户查询 | `auth_service` |
| `app/services/note_service.py` | 笔记 CRUD + 异步索引 Chroma | `note_service` |
| `app/services/document_service.py` | 文档上传、解析、入库 | `document_service` |
| `app/services/rag_service.py` | 混合检索 + 路由 + 提示词装配 | `rag_service` |
| `app/services/ai_service.py` | 编辑器任务（润色/续写/总结/翻译） | `ai_service` |
| `app/services/quota_service.py` | 笔记/文档/空间/AI 用量断言 | `quota_service` |
| `app/services/admin_service.py` | 管理员引导、用户管理、概览 | `admin_service` |
| `app/services/system_config_service.py` | 系统配置 CRUD、公开信息、类型转换 | `system_config_service` |
| `app/ai/model_router.py` | 双模型调度（任务类型 + 关键词） | `model_router`, `RouteDecision` |
| `app/ai/model_client.py` | OpenAI Compatible 流式客户端 + 降级 | `model_client`, `OpenAICompatibleStreamer` |
| `app/ai/prompts.py` | RAG / 编辑器任务提示词模板 | `rag_messages`, `editor_prompt` |
| `app/retrieval/chroma_store.py` | Chroma 封装、`user_id` 隔离、混合重排 | `chroma_store` |
| `app/retrieval/local_embeddings.py` | 字符 n-gram + Hashing Trick 向量化 | `local_embeddings` |
| `app/retrieval/splitter.py` | 结构感知切片（Markdown/标题/段落/句子/滑窗） | `split_text` |
| `app/utils/cache.py` | 内存 TTL 缓存 | `rag_cache`, `TTLCache` |
| `app/utils/file_parser.py` | PDF / DOCX / MD / TXT 解析 | `parse_text_file` |
| `app/utils/sse.py` | SSE 事件序列化 | `token_stream_to_sse` |
| `app/utils/text.py` | HTML 清洗 | `strip_html` |
| `tests_smoke.py` | 烟雾测试 | — |

---

## 6. 前端模块结构

```
frontend/src/
├── api/
│   ├── http.ts          # 基于 fetch 的 request/uploadForm 封装
│   ├── sse.ts           # SSE 解析 + 断线重试
│   └── types.ts         # 全局 TS 类型定义（User/Note/StreamMeta/...）
├── components/
│   ├── AuthView.vue      # 登录/注册视图
│   ├── LayoutShell.vue   # 三栏布局 + TopBar + 个人中心模态
│   ├── Sidebar.vue       # 笔记列表 + 搜索 + 过滤器 + 文档上传
│   ├── EditorPanel.vue   # Tiptap 富文本编辑器（专注模式/宽度切换/AI 助手）
│   ├── AiPanel.vue       # 右侧 AI 面板容器
│   ├── RagChat.vue       # RAG 问答流式 UI
│   ├── DocumentUploader.vue
│   ├── ProfileCenter.vue # 个人中心模态
│   ├── AdminDashboard.vue
│   ├── HelpDocs.vue
│   └── Resizer.vue       # 面板宽度拖拽
├── composables/useDebounce.ts
├── stores/
│   ├── app.ts            # 主题/语言/系统信息
│   ├── auth.ts           # token/user + 持久化
│   ├── notes.ts          # 笔记 CRUD + 当前激活 ID
│   └── admin.ts          # 管理员视图状态
├── i18n/index.ts         # vue-i18n zh-CN / en-US
├── utils/format.ts       # 字节/百分比格式化
├── App.vue
├── main.ts
├── env.d.ts
└── style.css             # 全局 CSS 变量、亮/暗主题
```

**状态管理**：使用 Pinia（`defineStore` Options API 风格），所有 Store 通过 `localStorage` 持久化 token / user / 主题 / 语言。

---

## 7. 数据模型与存储

### 7.1 SQLite Schema

```mermaid
erDiagram
    USERS ||--o{ NOTES : owns
    USERS ||--o{ DOCUMENTS : owns
    USERS ||--o{ AI_USAGE_DAILY : "tracks"

    USERS {
        int id PK
        text username UK
        text email UK
        text password_hash
        text role "user|admin"
        text status "active|disabled"
        int storage_quota_mb
        int note_quota
        int document_quota
        int ai_daily_quota
        text preferred_language
        text theme
        text created_at
        text last_login_at
    }
    NOTES {
        int id PK
        int user_id FK
        text title
        text content
        text created_at
        text updated_at
    }
    DOCUMENTS {
        int id PK
        int user_id FK
        text filename
        text file_path
        text file_type
        text status "uploaded|processing|indexed|failed"
        int chunk_count
        text error
        int file_size
        text created_at
        text updated_at
    }
    SYSTEM_CONFIGS {
        text key PK
        text value
        text value_type
        text category
        text label
        text description
        int is_secret
        int is_public
        int editable
        text updated_at
    }
    AUDIT_LOGS {
        int id PK
        int actor_user_id
        text action
        text target_type
        text target_id
        text detail
        text created_at
    }
    AI_USAGE_DAILY {
        int id PK
        int user_id FK
        text usage_date
        int request_count
        text updated_at
    }
```

**关键约束**：
- 所有外键级联删除：`ON DELETE CASCADE`
- `ai_usage_daily` 对 `(user_id, usage_date)` 唯一约束，防止双写
- WAL 模式 + `PRAGMA foreign_keys=ON`
- 启动时通过 `_add_column_if_missing` 实现平滑迁移，向已存在表添加新列（如 `role`/`status`/各类 quota）

### 7.2 Chroma 向量库

- **库类型**：`chromadb.PersistentClient`（嵌入式 HNSW 索引，cosine 距离）
- **集合名**：默认 `private_notes`
- **ID 格式**：`u{user_id}-{source_type}-{source_id}-{chunk_index}-{sha1_12}-{uuid8}`
- **Metadata**：`user_id` / `source_type`（note|document）/ `source_id` / `title` / `chunk_index` / `content_hash` / `length`
- **隔离策略**：写入按 `user_id` 命名，检索时强制 `where={"user_id": str(user_id)}`，杜绝跨用户泄露
- **混合重排**：`final_score = vector_score * 0.72 + lexical_score * 0.28`，融合余弦相似度与字符 n-gram 词法匹配

### 7.3 文件系统

- `data/app.db` — SQLite 数据库
- `data/uploads/user_<id>/<uuid>.<ext>` — 用户上传原文件
- `data/chroma/` — Chroma 持久化目录
- `.env` — 本地环境配置（不入库）

---

## 8. 关键数据流

### 8.1 RAG 问答流（带流式输出）

```mermaid
sequenceDiagram
    participant U as 用户浏览器
    participant F as 前端 (RagChat.vue)
    participant API as FastAPI (/api/chat/rag/stream)
    participant Q as QuotaService
    participant RAG as RagService
    participant CS as ChromaStore
    participant MR as ModelRouter
    participant MC as ModelClient
    participant LLM as LLM Gateway

    U->>F: 输入问题并点击"流式提问"
    F->>API: POST { question, model, top_k }
    API->>Q: assert_and_record_ai_usage(user)
    Q-->>API: ok / 403 QuotaExceeded
    API->>RAG: answer_stream(user_id, question, model, top_k)
    RAG->>CS: query(user_id, query, top_k)
    CS-->>RAG: 混合重排后的 context 列表
    RAG->>MR: route(task_type="rag", text)
    MR-->>RAG: RouteDecision(provider, reason)
    RAG->>MC: stream(provider, messages, temp=0.2)
    MC->>LLM: SSE POST /chat/completions
    LLM-->>MC: token 流
    MC-->>RAG: 异步 token
    RAG-->>API: (meta, token_iterator)
    API-->>F: SSE event: meta → token* → done
    F->>U: 打字机渲染 + 渲染来源卡
```

### 8.2 笔记写入与异步索引

```mermaid
sequenceDiagram
    participant F as 前端
    participant API as POST /api/notes
    participant NS as NoteService
    participant DB as SQLite
    participant Q as QuotaService
    participant BG as BackgroundTasks
    participant CS as ChromaStore
    participant C as rag_cache

    F->>API: { title, content }
    API->>NS: create_note(user, payload, background_tasks)
    NS->>Q: assert_can_create_note(user)
    Q-->>NS: ok / 403
    NS->>DB: INSERT INTO notes ...
    NS->>BG: add_task(index_note, user_id, note_id)
    NS-->>API: NoteOut
    API-->>F: 200 ok
    Note over BG,CS: 后台执行
    BG->>DB: SELECT * FROM notes
    BG->>CS: add_texts(..., chunks)
    CS->>CS: 先 delete_source 再写入新 chunk
    BG->>C: clear_prefix("rag:v2:{user_id}:")
```

### 8.3 文档上传与解析

```mermaid
sequenceDiagram
    participant F as 前端
    participant API as POST /api/documents/upload
    participant DS as DocumentService
    participant FS as data/uploads/user_<id>
    participant Q as QuotaService
    participant BG as BackgroundTasks
    participant P as file_parser
    participant SP as splitter
    participant CS as ChromaStore

    F->>API: multipart/form-data
    API->>DS: upload(user, file, background_tasks)
    DS->>FS: 写入 uuid 命名的文件
    DS->>Q: assert_can_upload(user, file_size)
    Q-->>DS: ok / 403 / 413
    DS->>DB: INSERT documents (status=uploaded)
    DS->>BG: add_task(process_document, ...)
    DS-->>API: DocumentOut
    API-->>F: "文件已上传，后台正在解析入库"

    Note over BG,CS: 后台执行
    BG->>DB: status=processing
    BG->>P: parse_text_file(path)
    alt PDF
        P->>P: PyPDF2 逐页抽取，注入 # Page N 标记
    else DOCX
        P->>P: python-docx 提取段落 + 表格
    else MD/TXT
        P->>P: 直接 utf-8 读取
    end
    BG->>SP: split_text(text) → 结构感知切片
    BG->>CS: add_texts(source_type=document, ...)
    BG->>DB: status=indexed, chunk_count=N
```

---

## 9. 安全设计

| 层面 | 措施 |
|------|------|
| **密码** | PBKDF2-HMAC-SHA256, 120,000 轮 + 16 字节随机盐 + `hmac.compare_digest` 防时序攻击 |
| **鉴权** | JWT (HS256)，默认 7 天过期；`Authorization: Bearer <token>` 注入 `get_current_user` 依赖 |
| **权限分级** | `require_admin` 依赖装饰所有 `/api/admin/*` 路由；普通用户访问受限 |
| **用户隔离** | Chroma 检索强制 `user_id` 过滤；SQLite 全部 CRUD 带 `WHERE user_id = ?`；文件按 `user_<id>` 目录隔离 |
| **资源配额** | 笔记数 / 文档数 / 存储空间 / 每日 AI 调用次数，四项独立配额 |
| **配置保密** | API Key 标记 `is_secret=1`，列表接口默认脱敏（仅前后 4 位），需 `?reveal_secret=true` 才可显式读取 |
| **CORS** | 通过 `CORS_ORIGINS` 显式白名单，支持 `credentials` |
| **大模型防注入** | RAG System Prompt 明确要求"严格基于私有知识片段回答"；`rag_messages` 在没有片段时返回"当前私有知识库中没有足够信息回答该问题" |
| **审计日志** | 管理员的更新/删除/重置密码/配置变更全部写入 `audit_logs` |

---

## 10. 配置中心

系统所有可变参数统一由 `system_configs` 表管理，启动时由 `system_config_service.bootstrap()` 写入默认值。

| 分类 | Key 列表 | 可编辑 |
|------|---------|--------|
| **basic** | `app_name`, `app_version`, `app_description` | ✅ |
|  | `env`, `api_prefix` | ❌ |
| **rag** | `chroma_collection`, `default_top_k`, `chunk_size`, `chunk_overlap` | ✅ |
|  | `local_embedding_dim` | ❌ |
| **ai** | `qwen_base_url`, `qwen_chat_model`, `qwen_api_key`(secret) | ✅ |
|  | `deepseek_base_url`, `deepseek_chat_model`, `deepseek_api_key`(secret) | ✅ |
| **quota** | `default_user_storage_mb`, `default_user_note_quota`, `default_user_document_quota`, `default_user_ai_daily_quota`, `max_upload_file_mb` | ✅ |
| **ui** | `supported_languages`, `supported_themes`（public） | ✅ |

**热更新机制**：每次模型调用前通过 `system_config_service.get_value()` 读取最新配置，无需重启进程。

---

## 11. 扩展点

| 场景 | 扩展方式 |
|------|---------|
| **替换 Embedding 模型** | 继承 `langchain_core.embeddings.Embeddings`，替换 `local_embeddings` 即可 |
| **新增文档格式** | 在 `app/utils/file_parser.py` 增加解析分支，更新 `document_service.ALLOWED_SUFFIXES` |
| **新增编辑器任务** | 在 `app/ai/prompts.py` 的 `editor_prompt` 增加任务映射，在 `model_router.qwen_tasks` 增补 |
| **新增路由** | 在 `app/routers/` 增加文件，在 `app/main.py` `app.include_router` 注册 |
| **新增权限角色** | 扩展 `users.role` 枚举，在 `deps.py` 增加 `require_<role>` 依赖 |
| **前端主题** | 修改 `frontend/src/style.css` 的 `:root` / `.dark` CSS 变量 |
| **新增语言** | 在 `frontend/src/i18n/index.ts` 增加语言包，更新 `supported_languages` 配置 |

---

## 12. 性能与限额

| 指标 | 当前值 | 配置位置 |
|------|--------|---------|
| 单文件上传 | 默认 50 MB | `max_upload_file_mb` |
| 切片长度 | 800 字符 | `chunk_size` |
| 切片重叠 | 120 字符 | `chunk_overlap` |
| 默认检索 Top-K | 5 | `default_top_k` |
| 向量维度 | 384 | `local_embedding_dim` |
| RAG 缓存 TTL | 300 秒 | `cache_ttl_seconds` |
| JWT 有效期 | 10080 分钟（7 天） | `jwt_expire_minutes` |
| LLM 超时 | 60 秒 | `httpx.AsyncClient(timeout=60)` |
| LLM 调用温度 | RAG 0.2 / Editor 0.35 | 代码常量 |

---

## 13. 依赖清单

### 后端 (`backend/requirements.txt`)

| 包 | 版本约束 | 用途 |
|----|---------|------|
| fastapi | >= 0.115.0 | Web 框架 |
| uvicorn[standard] | >= 0.32.0 | ASGI 服务器 |
| pydantic-settings | >= 2.6.0 | 配置中心 |
| aiosqlite | >= 0.20.0 | 异步 SQLite 驱动 |
| python-jose[cryptography] | >= 3.3.0 | JWT |
| python-multipart | >= 0.0.12 | 文件上传 |
| httpx | >= 0.27.0 | OpenAI Compatible 调用 |
| chromadb | >= 0.5.0 | 嵌入式向量库 |
| langchain / langchain-core | >= 0.3.0 | Embeddings 抽象 |
| pypdf | >= 5.0.0 | PDF 解析 |
| python-docx | >= 1.1.2 | Word 解析 |
| email-validator | >= 2.2.0 | EmailStr 校验 |

### 前端 (`frontend/package.json`)

| 包 | 版本约束 | 用途 |
|----|---------|------|
| vue | ^3.5.13 | 视图框架 |
| naive-ui | ^2.41.0 | 组件库 |
| pinia | ^2.3.0 | 状态管理 |
| vue-i18n | ^10.0.4 | 国际化 |
| @tiptap/vue-3 + starter-kit | ^2.10.4 | 富文本编辑器 |
| @tiptap/extension-* | ^2.10.4 | highlight/image/link/table/task-list/text-align/underline/placeholder |
| vite | ^6.0.5 | 构建工具 |
| typescript | ^5.7.2 | 类型系统 |
| vue-tsc | ^2.2.0 | 类型检查 |
| tailwindcss / postcss / autoprefixer | ^3.x | 工程化 CSS（与全局 style.css 协同） |

---

## 14. 已知限制

1. **本地 Hash Embedding**：当前 `LocalHashEmbeddings` 为字符 n-gram 哈希实现，适合毕设演示与离线运行；语义召回质量弱于 `sentence-transformers/BGE`。生产环境可平滑替换。
2. **单实例部署**：SQLite + Chroma 文件锁不支持多机水平扩展。
3. **LLM 调用串行**：每个 SSE 响应独立 `httpx.AsyncClient`，无连接复用；高并发场景需替换为共享连接池。
4. **前端无路由**：单页布局通过组件切换（`LayoutShell` 中 `view` 状态），未使用 vue-router。
5. **i18n 仅两语种**：内置 `zh-CN` / `en-US`，扩展需补充翻译文件并更新配置中心。

---

## 附录 A：环境变量（.env）

完整变量清单参见 `backend/.env.example`，关键变量：

```ini
APP_NAME=Multi Model Notes Agent
APP_VERSION=2.0.0
APP_DESCRIPTION=多模型智能协作笔记系统
API_PREFIX=/api
ENV=dev

DATABASE_URL=sqlite:///./data/app.db
STORAGE_DIR=./data
UPLOAD_DIR=./data/uploads
CHROMA_DIR=./data/chroma
CHROMA_COLLECTION=private_notes

CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
JWT_SECRET=change-me-to-a-long-random-secret
JWT_EXPIRE_MINUTES=10080

ADMIN_USERNAME=admin
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=Admin@123456

DEFAULT_USER_STORAGE_MB=512
DEFAULT_USER_NOTE_QUOTA=200
DEFAULT_USER_DOCUMENT_QUOTA=100
DEFAULT_USER_AI_DAILY_QUOTA=300
MAX_UPLOAD_FILE_MB=50

QWEN_API_KEY=
QWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
QWEN_CHAT_MODEL=qwen-plus

DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_CHAT_MODEL=deepseek-chat

DEFAULT_TOP_K=5
CHUNK_SIZE=800
CHUNK_OVERLAP=120
LOCAL_EMBEDDING_DIM=384
CACHE_TTL_SECONDS=300
SUPPORTED_LANGUAGES=zh-CN,en-US
SUPPORTED_THEMES=light,dark,system
```

## 附录 B：变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-12 | v2.0 | 文档全面重写，覆盖真实代码实现 |
| 2026-06-08 | v1.0 | DocWeaver 自动生成初版（待补充） |
