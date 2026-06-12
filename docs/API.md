# API 文档

> Multi Model Notes Agent · REST + SSE 接口参考
>
> 文档版本：v2.0
> 最后更新：2026-06-12
> Base URL：`http://<host>:<port><API_PREFIX>`（默认 `http://localhost:8000/api`）
> 鉴权方式：除 `/health`、`/system/public`、`/auth/register`、`/auth/login` 外，所有接口需 `Authorization: Bearer <token>`

---

## 1. 通用约定

### 1.1 统一响应封装

```json
{ "success": true,  "message": "ok", "data": <payload> }
{ "success": false, "message": "错误描述", "code": 400 }
```

错误码沿用 HTTP 状态码语义（`400`/`401`/`403`/`404`/`413` 等）。

### 1.2 鉴权

```http
GET /api/notes HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

- JWT 有效期默认 7 天，存于 `localStorage` 键 `token`
- 用户信息存于 `localStorage` 键 `user`

### 1.3 SSE 协议

流式接口使用 `text/event-stream`，事件格式：

```
event: meta
data: {"provider":"qwen","reason":"...","sources":[...]}

event: token
data: {"token":"你"}

event: token
data: {"token":"好"}

event: done
data: {"ok":true}
```

### 1.4 角色与配额

| 角色 | 能力 |
|------|------|
| `user` | 笔记/文档/AI 全部能力，受个人配额约束 |
| `admin` | 同 user + 用户管理、配置中心、审计日志；AI 调用不计入每日配额 |

---

## 2. 接口清单（按模块分组）

| 模块 | 端点数 | 前缀 |
|------|--------|------|
| Health | 1 | `/api/health` |
| System | 1 | `/api/system` |
| Auth | 4 | `/api/auth` |
| Notes | 5 | `/api/notes` |
| Documents | 2 | `/api/documents` |
| Chat (RAG) | 1 | `/api/chat` |
| AI (Editor) | 1 | `/api/ai` |
| Admin | 9 | `/api/admin` |
| **合计** | **24** | — |

---

## 3. Health

### `GET /api/health`
健康检查，无需鉴权。

**响应**

```json
{ "success": true, "message": "ok", "data": { "status": "running", "message": "Hello Multi Model Notes Agent" } }
```

---

## 4. System

### `GET /api/system/public`
获取公开的系统信息（应用名/版本/支持的语言与主题）。无需鉴权，用于前端启动时初始化展示。

**响应** `data`

| 字段 | 类型 | 说明 |
|------|------|------|
| `app_name` | string | 后台可配置，默认 `Multi Model Notes Agent` |
| `app_version` | string | 默认 `2.0.0` |
| `app_description` | string | 默认 `多模型智能协作笔记系统` |
| `supported_languages` | string[] | `["zh-CN","en-US"]` |
| `supported_themes` | string[] | `["light","dark","system"]` |

---

## 5. Auth

### `POST /api/auth/register`
用户注册。注册成功后直接返回登录态。

**Body** (`UserRegister`)

| 字段 | 类型 | 校验 |
|------|------|------|
| `username` | string | 2-32 字符，唯一 |
| `email` | string | EmailStr，唯一 |
| `password` | string | 6-128 字符 |

**响应** `data` (`TokenOut`)

```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "user": { "id": 2, "username": "alice", "email": "alice@x.com", "role": "user", "status": "active", "...": "..." }
}
```

**错误**：`400 用户名或邮箱已存在`

### `POST /api/auth/login`

**Body** (`UserLogin`)

| 字段 | 类型 |
|------|------|
| `username_or_email` | string |
| `password` | string |

**响应**：同 register，成功时同步 `last_login_at`。

**错误**：`401 账号或密码错误` / `403 账号已被禁用，请联系管理员`

### `GET /api/auth/me`
获取当前登录用户信息（带 usage 统计）。

**响应** `data`

```json
{
  "id": 2, "username": "alice", "email": "...", "role": "user", "status": "active",
  "storage_quota_mb": 512, "note_quota": 200, "document_quota": 100, "ai_daily_quota": 300,
  "preferred_language": "zh-CN", "theme": "system",
  "created_at": "2026-06-12 10:00:00", "last_login_at": "2026-06-12 12:00:00",
  "usage": {
    "note_count": 12,
    "document_count": 3,
    "storage_bytes": 1048576,
    "ai_requests_today": 8
  }
}
```

### `PUT /api/auth/preferences`
更新个人偏好。

**Body** (`UserPreferenceUpdate`)

| 字段 | 类型 | 校验 |
|------|------|------|
| `preferred_language` | string? | 自由字符串，建议与 `supported_languages` 一致 |
| `theme` | enum? | `light` / `dark` / `system` |

---

## 6. Notes

### `GET /api/notes`
列出当前用户全部笔记，按 `updated_at DESC`。

**响应** `data`: `NoteOut[]`

| 字段 | 类型 |
|------|------|
| `id` | int |
| `title` | string |
| `content` | string (HTML) |
| `created_at` | string (SQLite datetime) |
| `updated_at` | string |

### `POST /api/notes`
创建笔记。**后台异步**触发 Chroma 重新索引。

**Body** (`NoteCreate`)

| 字段 | 类型 | 默认 |
|------|------|------|
| `title` | string (max 200) | `未命名笔记` |
| `content` | string | `""` |

**响应** `data`: `NoteOut`

**错误**：`403 笔记数量已达到当前账号配额`

### `PUT /api/notes/{note_id}`
更新笔记标题或内容。**后台异步**重新索引。

**Body** (`NoteUpdate`)

| 字段 | 类型 |
|------|------|
| `title` | string? |
| `content` | string? |

**错误**：`404 笔记不存在`

### `DELETE /api/notes/{note_id}`
删除笔记。同步从 Chroma 删除其 chunks，并清空该用户 RAG 缓存。

**响应** `data`: `true`

### `GET /api/notes/usage/summary`
获取当前用户的配额与用量快照。

**响应** `data`

```json
{
  "usage": {
    "note_count": 12,
    "document_count": 3,
    "storage_bytes": 1048576,
    "ai_requests_today": 8
  },
  "quota": {
    "storage_quota_mb": 512,
    "note_quota": 200,
    "document_quota": 100,
    "ai_daily_quota": 300
  }
}
```

---

## 7. Documents

### `GET /api/documents`
列出当前用户全部文档。

**响应** `data`: `DocumentOut[]`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | int | |
| `filename` | string | 用户上传时的原始文件名 |
| `file_type` | string | `pdf`/`docx`/`doc`/`md`/`markdown`/`txt` |
| `status` | enum | `uploaded` / `processing` / `indexed` / `failed` |
| `chunk_count` | int | 索引的 chunk 数量 |
| `error` | string | 失败原因 |
| `file_size` | int | 字节 |
| `created_at` / `updated_at` | string | |

### `POST /api/documents/upload`
上传文档。立即返回 `uploaded` 状态，后台异步解析 + 切片 + 入库。

**Form Data**

| 字段 | 类型 | 说明 |
|------|------|------|
| `file` | File | 允许后缀：`.pdf`/`.docx`/`.doc`/`.md`/`.markdown`/`.txt` |

**响应** `message`: `文件已上传，后台正在解析入库`

**错误**：
- `400 仅支持 PDF/Word/Markdown/TXT`
- `403 用户空间不足，请联系管理员扩容`
- `403 文档数量已达到当前账号配额`
- `413 单文件不能超过 {N} MB`

---

## 8. Chat (RAG)

### `POST /api/chat/rag/stream`
基于私有知识库的流式问答。SSE 响应。

**Body** (`ChatRequest`)

| 字段 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `question` | string (min 1) | 必填 | 用户问题 |
| `model` | enum | `auto` | `auto` / `qwen` / `deepseek`，`auto` 时由 `model_router` 决策 |
| `top_k` | int? | 配置 `default_top_k` | 检索片段数 |

**SSE 事件**

1. `event: meta`

```json
{
  "provider": "deepseek",
  "reason": "RAG/推理/代码任务优先使用 DeepSeek",
  "algorithm": "hybrid-vector-lexical-rerank",
  "sources": [
    {
      "title": "示例笔记",
      "source_type": "note",
      "score": 0.4123,
      "vector_score": 0.5031,
      "lexical_score": 0.2872,
      "preview": "标题前缀 + 切片段前 180 字符"
    }
  ]
}
```

2. `event: token` 逐字推送：`{ "token": "你" }`
3. `event: done` `{ "ok": true }`
4. `event: error` `{ "message": "..." }`

**错误**（在调用前置检查阶段返回 HTTP）：
- `403 今日 AI 调用次数已达到配额`

---

## 9. AI (Editor)

### `POST /api/ai/editor/stream`
编辑器内 AI 助手：润色 / 续写 / 总结 / 翻译。SSE 响应。

**Body** (`EditorAIRequest`)

| 字段 | 类型 | 默认 | 说明 |
|------|------|------|------|
| `task` | enum | 必填 | `polish` / `continue` / `summarize` / `translate` |
| `content` | string | 必填 | 编辑器全文（用于上下文） |
| `selected_text` | string | `""` | 选中的文本（优先以此作为处理对象） |
| `target_language` | string | `中文` | 仅 translate 任务生效 |
| `model` | enum | `auto` | `auto` / `qwen` / `deepseek` |

**SSE 事件**

1. `event: meta`

```json
{
  "provider": "qwen",
  "reason": "文本处理/对话类任务优先使用通义千问",
  "task": "polish"
}
```

2. `event: token` / `event: done` / `event: error` 同 Chat。

**任务 → 提示词映射**

| task | 行为 |
|------|------|
| `polish` | 润色文本，保持原意，提升表达 |
| `continue` | 基于文本自然续写，保持上下文 |
| `summarize` | 输出要点式摘要 |
| `translate` | 翻译为 `target_language` |

---

## 10. Admin

> 全部端点需要管理员权限（`require_admin`），即 `Authorization` Token 解析后 `role == "admin"`。

### `GET /api/admin/overview`
返回系统总览。

**响应** `data`

| 字段 | 类型 | 说明 |
|------|------|------|
| `users` | int | 总用户数 |
| `admins` | int | 管理员数 |
| `disabled_users` | int | 停用账号数 |
| `notes` | int | 全平台笔记总数 |
| `documents` | int | 文档数 |
| `storage_bytes` | int | 已用存储 |
| `chunks` | int | 向量库 chunk 总数 |
| `ai_requests_today` | int | 今日全平台 AI 调用次数 |

### `GET /api/admin/users?keyword=xxx`
列出用户（管理员排除自己不会被隐去）。`keyword` 可选，按 username/email 模糊搜索。

**响应** `data`: `AdminUser[]`（每项含 `usage` 统计）

### `PUT /api/admin/users/{user_id}`
更新用户字段。

**Body** (`AdminUserUpdate`)

| 字段 | 校验 |
|------|------|
| `role` | `admin` / `user`；**禁止修改自己** |
| `status` | `active` / `disabled` |
| `storage_quota_mb` | 1 - 102400 |
| `note_quota` | 1 - 100000 |
| `document_quota` | 1 - 100000 |
| `ai_daily_quota` | 0 - 100000 |
| `preferred_language` | string |
| `theme` | `light` / `dark` / `system` |

**错误**：`404 用户不存在` / `400 不能修改自己的角色`

### `POST /api/admin/users/{user_id}/reset-password`

**Body** (`AdminPasswordReset`)

| 字段 | 校验 |
|------|------|
| `password` | 6-128 字符 |

### `DELETE /api/admin/users/{user_id}`
硬删除用户（外键级联清理其笔记/文档/AI 用量记录）。

### `GET /api/admin/configs?reveal_secret=false`
列出系统配置。

- 不传 `reveal_secret` 或为 `false`：`is_secret=1` 的项值显示为 `xxxx****yyyy`
- 传 `reveal_secret=true`：显式返回真实值

**响应** `data`: `SystemConfigOut[]`

| 字段 | 说明 |
|------|------|
| `key` / `value` / `value_type` | 配置键值 |
| `category` | `basic` / `backend` / `rag` / `ai` / `quota` / `ui` |
| `label` / `description` | 后台显示用 |
| `is_secret` / `is_public` / `editable` | bool |
| `updated_at` | string |

### `PUT /api/admin/configs/{key}`
更新单个配置。

**Body** (`SystemConfigUpdate`)

```json
{ "value": "新值" }
```

**错误**：`404 配置项不存在` / `400 不可编辑`

### `PUT /api/admin/configs`
批量更新。

**Body** (`SystemConfigBulkUpdate`)

```json
{ "items": { "default_top_k": "8", "max_upload_file_mb": "80" } }
```

**响应** `data`: `{ "updated": 2 }`

### `GET /api/admin/audit-logs?limit=50`
查看审计日志。`limit` 取值 1-200，默认 50。

**响应** `data`（节选字段）

| 字段 | 说明 |
|------|------|
| `id` | |
| `actor_user_id` | 操作者；0 表示系统 |
| `action` | 例如 `update_user` / `reset_password` / `update_config` |
| `target_type` | `user` / `config` |
| `target_id` | 目标 ID 字符串 |
| `detail` | JSON 文本或描述 |
| `created_at` | |

---

## 11. 数据模型（响应字段参考）

### `UserOut`

| 字段 | 类型 |
|------|------|
| `id` | int |
| `username` | string |
| `email` | string |
| `role` | `admin` / `user` |
| `status` | `active` / `disabled` |
| `storage_quota_mb` | int |
| `note_quota` | int |
| `document_quota` | int |
| `ai_daily_quota` | int |
| `preferred_language` | string |
| `theme` | `light` / `dark` / `system` |
| `created_at` | string |
| `last_login_at` | string \| null |

### `NoteOut`

| 字段 | 类型 |
|------|------|
| `id` | int |
| `title` | string |
| `content` | string (HTML 片段) |
| `created_at` / `updated_at` | string |

### `DocumentOut`

见上文 §7。

### `StreamMeta.sources[]`

| 字段 | 类型 | 说明 |
|------|------|------|
| `title` | string | 来源标题（笔记标题或文件名） |
| `source_type` | `note` / `document` | |
| `score` | float | 混合重排分 |
| `vector_score` | float | 余弦相似度（1 - distance） |
| `lexical_score` | float | 字符 n-gram 词法匹配分 |
| `preview` | string | 内容前 180 字符 |

---

## 12. 错误码速查

| HTTP | 触发场景 |
|------|---------|
| 400 | 入参校验失败 / 业务校验失败（重复用户名、不可编辑配置） |
| 401 | Token 缺失 / 无效 / 过期 / 用户不存在 |
| 403 | 账号被禁用 / 非管理员访问 admin / 配额超限 / 禁止改自己角色 |
| 404 | 资源不存在 |
| 413 | 单文件超过 `max_upload_file_mb` |
| 422 | Pydantic 校验失败 |
| 500 | 未捕获异常 |

---

## 13. 调用示例（curl）

### 登录

```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username_or_email":"admin","password":"Admin@123456"}'
```

### 列出笔记

```bash
TOKEN=eyJ...
curl http://localhost:8000/api/notes -H "Authorization: Bearer $TOKEN"
```

### 上传文档

```bash
curl -X POST http://localhost:8000/api/documents/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@/path/to/spec.pdf"
```

### RAG 流式问答（curl + ncat 演示 SSE）

```bash
curl -N -X POST http://localhost:8000/api/chat/rag/stream \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"question":"项目支持哪些文档格式？","top_k":5}'
```

### 编辑器润色（SSE）

```bash
curl -N -X POST http://localhost:8000/api/ai/editor/stream \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"task":"polish","content":"这段文字写得不太顺","selected_text":"这段文字写得不太顺"}'
```

### 管理员更新配置

```bash
curl -X PUT http://localhost:8000/api/admin/configs/default_top_k \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -d '{"value":"8"}'
```

---

## 14. 前端调用约定

| 文件 | 用途 |
|------|------|
| `src/api/http.ts` | `request<T>(path, init)` / `uploadForm<T>(path, formData)`，自动注入 Bearer，解析 `{ success, data }` 包装 |
| `src/api/sse.ts` | `streamPost(path, payload, { onMeta, onToken, onDone, onError }, retries=1)`，内置断线重试 |
| `src/api/types.ts` | 与本文件字段一一对应的 TS 类型，详见 `types.ts` |

前端默认 `API_BASE = import.meta.env.VITE_API_BASE || ''`（即相对路径，由 Vite dev server 代理到后端）。

---

## 15. 变更记录

| 日期 | 版本 | 变更 |
|------|------|------|
| 2026-06-12 | v2.0 | 基于实际代码重写完整接口文档 |
| 2026-06-08 | v1.0 | DocWeaver 自动生成初版 |
