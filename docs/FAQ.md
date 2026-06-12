# 常见问题（FAQ）

> 适用版本：Multi Model Notes Agent Professional Edition v2.0.0
> 适用人群：终端用户、二开开发者、运维

本文档汇总使用过程中最高频的问题与解答。**先看这里再问**，可以节省大量沟通成本。

---

## 目录

- [A. 安装与启动](#a-安装与启动)
- [B. 账户与权限](#b-账户与权限)
- [C. 笔记与编辑器](#c-笔记与编辑器)
- [D. 文档与知识库](#d-文档与知识库)
- [E. RAG 问答与 AI](#e-rag-问答与-ai)
- [F. 管理后台](#f-管理后台)
- [G. 性能与限制](#g-性能与限制)
- [H. 部署与安全](#h-部署与安全)

---

## A. 安装与启动

### Q1：需要安装哪些外部服务（MySQL、Redis、Docker）吗？

**不需要**。本项目以「零外部服务」为设计原则：

- 数据库：嵌入式 SQLite（`aiosqlite`），文件位于 `backend/data/app.db`；
- 向量库：嵌入式 Chroma，持久化目录为 `backend/data/chroma`；
- 缓存：进程内 `TTLCache`（无 Redis）；
- 文档存储：本地文件系统 `backend/data/uploads/user_<id>/`。

只需 Python 3.10+（**推荐 3.12**）与 Node 18+，不依赖任何容器或独立进程。

### Q2：Windows 上启动后端报错 `'python' 不是内部或外部命令`？

- 安装 Python 时勾选「Add Python to PATH」，或
- 使用 `py -3.12 main.py` 替代 `python main.py`（推荐，`py` 启动器可指定 Python 3.12），或
- 在 VSCode 的 PowerShell 终端使用 `python` 命令前先执行 `where python` 确认可执行文件存在。

### Q3：前端 `pnpm install` / `npm install` 报 `EACCES` / `EPERM` 错误？

- Windows：以管理员身份运行终端，或关闭杀毒软件对 `node_modules` 的实时扫描；
- macOS / Linux：避免使用 `sudo npm install -g`，改用 [nvm](https://github.com/nvm-sh/nvm) 安装 Node；如必须用全局权限，请执行：
  ```bash
  sudo chown -R $(whoami) ~/.npm
  sudo chown -R $(whoami) /usr/local/lib/node_modules
  ```
- 推荐改用 **pnpm**（项目已提供 `pnpm-lock.yaml`）：`npm install -g pnpm`，然后 `pnpm i`。

### Q4：首次启动后端会做什么？

1. 创建 `backend/data/` 目录结构；
2. 打开 SQLite 并应用 schema；
3. 写入 `system_configs` 默认配置（24 项）；
4. 自动创建管理员账号（`admin / Admin@123456`，**首次登录后必须修改**）；
5. 初始化 Chroma 集合（`private_notes`）；
6. 准备就绪，接受请求。

### Q5：访问 `http://localhost:5173` 显示空白页？

- 确认后端 `http://localhost:8000/api/health` 返回 200；
- 打开 DevTools → Console，常见错误：
  - `CORS error`：检查 `backend/.env` 的 `CORS_ORIGINS` 是否包含 `http://localhost:5173`；
  - `401 Unauthorized`：JWT 过期，重新登录；
  - `Network request failed`：后端未启动或端口被占用。

### Q6：如何重置整个系统到出厂状态？

```bash
# 停止后端进程
rm -rf backend/data          # 删除 SQLite、Chroma、上传文件
# 重新启动后端，会自动重新初始化
python backend/main.py
```

> 警告：此操作会删除所有用户、笔记、文档与知识库；**不可恢复**。

---

## B. 账户与权限

### Q7：默认管理员账号是什么？

```text
用户名：admin
密码：Admin@123456
邮箱：admin@example.com
```

可通过 `backend/.env` 中的 `ADMIN_USERNAME` / `ADMIN_EMAIL` / `ADMIN_PASSWORD` 修改。**首次登录后请通过「个人中心 → 修改密码」立即改密。**

### Q8：忘记管理员密码怎么办？

```bash
# 方案 1：直接改库（推荐）
sqlite3 backend/data/app.db "UPDATE users SET password_hash = '<new-hash>' WHERE username = 'admin';"
# 用 Python 脚本生成 hash：
python -c "from app.core.security import hash_password; print(hash_password('新密码'))"
```

```bash
# 方案 2：删除 data，重启后会自动用 .env 中的 ADMIN_PASSWORD 重建
rm backend/data/app.db
python backend/main.py
```

### Q9：普通用户能否看到管理后台入口？

不能。「管理后台」入口仅对 `role = 'admin'` 的用户可见。普通用户访问 `/api/admin/*` 接口会得到 `403 Forbidden`。

### Q10：能否禁用某个用户？

可以。管理员进入「用户管理」，将该用户 `status` 改为 `disabled`。该用户已签发的 JWT 仍可访问只读接口（直到 Token 过期），但任何写操作都会被 `403 Forbidden` 拒绝。

### Q11：用户配额是怎么生效的？

| 资源 | 字段 | 默认值 | 触发拒绝的入口 |
| --- | --- | ---: | --- |
| 笔记数 | `note_quota` | 200 | `POST /api/notes` |
| 文档数 | `document_quota` | 100 | `POST /api/documents/upload` |
| 存储空间 | `storage_quota_mb` | 512 MB | 上传时 |
| 每日 AI 请求 | `ai_daily_quota` | 300 | `POST /api/chat/rag/stream`、`POST /api/ai/editor/stream` |

> 管理员账户不计入每日 AI 配额（`quota_service.assert_and_record_ai_usage` 中对 `role='admin'` 直接 return）。

---

## C. 笔记与编辑器

### Q12：笔记会自动保存吗？

是的。Tiptap 编辑器在 `EditorPanel.vue` 中通过 `watch(content, debounce(800ms))` 自动调用 `PUT /api/notes/{id}`，同时会触发 `note_service.index_note` 后台任务重新写入 Chroma。

### Q13：笔记内容溢出了卡片怎么办？

已修复（v2.0.0+）。核心样式如下：

```css
.editor-card {
  height: 100%;
  max-height: 100%;
  overflow: hidden;
}
.editor-content {
  overflow-y: auto;
}
.tiptap {
  min-height: 0;       /* 不再强制 calc(100vh - 280px) */
}
```

如仍出现异常，请清理浏览器缓存或确认 `frontend/src/style.css` 已更新到最新版本。

### Q14：编辑器支持哪些格式？

- 基础：加粗、斜体、下划线、删除线、代码、行内代码、链接；
- 块级：标题 H1–H6、有序/无序列表、任务列表、引用块、代码块、分隔线；
- 表格：插入表格（行列可调）；
- 媒体：图片粘贴 / 上传（需在管理后台配置静态文件服务）、链接；
- 文本对齐：左 / 中 / 右 / 两端对齐；
- 高亮：背景色高亮（`@tiptap/extension-highlight`）。

### Q15：能导入 / 导出 Markdown 吗？

- **导入**：粘贴 Markdown 到编辑器，Tiptap 会自动解析；
- **导出**：编辑器「导出」按钮会触发 Markdown 文本下载；当前版本提供前端导出，暂不支持「保留表格 / 图片」的完美往返。

### Q16：检索来源折叠后背景透明，看到下方内容怎么办？

已修复（v2.0.0+）。`.source-item` 容器设置 `background-color: rgb(var(--bg-elevated))` + `isolation: isolate;` 创建独立层叠上下文，确保背景不透明、不与下方内容视觉重叠。如仍出现异常，请检查：

1. 浏览器是否启用了「降低透明度」系统设置；
2. 是否安装了影响 z-index 的浏览器扩展；
3. `frontend/src/style.css` 中深色模式 `--bg-elevated` 是否为 `48 54 76` 或更高对比度值。

---

## D. 文档与知识库

### Q17：支持哪些文档格式？

| 格式 | 后缀 | 解析器 |
| --- | --- | --- |
| PDF | `.pdf` | `pypdf.PdfReader.extract_text` |
| Word | `.docx` / `.doc` | `python-docx` |
| Markdown | `.md` / `.markdown` | `Path.read_text` |
| 纯文本 | `.txt` | `Path.read_text` |

### Q18：PDF 上传后一直 processing 怎么办？

常见原因：

1. **PDF 是扫描件（无文字层）**：用 Adobe Acrobat / ABBYY 先行 OCR；
2. **PDF 加密 / 受保护**：先用工具去除密码；
3. **文件超过 50 MB**：管理员在管理后台调整 `max_upload_file_mb`；
4. **后端 OOM**：检查服务器内存（`dmesg | grep -i oom`），扩容后重试。

### Q19：上传后多久可以参与 RAG 检索？

取决于文件大小：

| 大小 | 典型耗时 |
| --- | --- |
| < 1 MB | 1 – 3 秒 |
| 1 – 10 MB | 5 – 15 秒 |
| 10 – 50 MB | 20 – 60 秒 |

可通过文档卡片状态查看：`uploaded` → `processing` → `indexed`（或 `failed`，点击查看错误信息）。

### Q20：删除文档会同步删除向量吗？

会。`document_service.process_document` 在写入前会先调用 `chroma_store.delete_source(user_id, source_type="document", source_id=doc_id)`；同时在删除接口（`DELETE /api/documents/{id}`）也会同步清理。

### Q21：可以分享文档给其他用户吗？

当前 1.x 版本每个用户知识库是隔离的，暂不支持跨用户分享。如需共享，请联系管理员迁移数据。

### Q22：能离线使用 RAG 吗？

**可以**。本项目使用本地 Hash / N-gram Embedding（`LocalHashEmbeddings`），**不依赖**云端 embedding API。即便 `QWEN_API_KEY` / `DEEPSEEK_API_KEY` 全部为空，系统也会走「本地降级流式输出」，保留打字机效果与 RAG 约束 Prompt（仅回答内容为预置文案）。配置 Key 后自动切换为真实模型流式回答。

---

## E. RAG 问答与 AI

### Q23：RAG 是什么？

RAG = Retrieval-Augmented Generation（检索增强生成）。本项目实现：

1. 用户提问 → 本地向量化
2. Chroma 按 `user_id` 过滤检索 Top-K × 4 候选
3. 词法 + 向量混合重排，取 Top-K
4. 把片段连同问题一起给大模型
5. 大模型严格基于片段回答，SSE 流式返回
6. 回答完成后展示「检索来源」面板

详见 [RAG 问答怎么使用.md](RAG%20%E9%97%AE%E7%AD%94%E6%80%8E%E4%B9%88%E4%BD%BF%E7%94%A8.md)。

### Q24：为什么「自动调度」下简单问题也用 DeepSeek？

可能原因：

- 文本长度 > 600 字符（包含过多上下文）；
- 命中关键词（推理 / 证明 / 代码 / 架构 / 算法 / 检索 / 调试 / debug …）；
- 手动指定了 DeepSeek。

如需强制走通义千问，可在前端 AI 工作台选择「通义千问」或在接口 `model` 字段传 `qwen`。

### Q25：检索来源得分是怎么算的？

`vector_score × 0.72 + lexical_score × 0.28`

- `vector_score = max(0, 1 - cosine_distance)`，范围 0 – 1；
- `lexical_score = |query_terms ∩ doc_terms| / sqrt(|query_terms| × |doc_terms|)`，Jaccard-like 归一化；
- 短问题依赖词法得分更明显，长问题依赖向量得分更明显。

### Q26：Top-K 越大越好吗？

不一定。

- 增大 Top-K：覆盖更全，但 Prompt 中上下文变长，可能「淹没」核心片段；
- 减小 Top-K：聚焦更准，但可能漏掉跨文档关联信息。

建议从 5 起步，根据回答质量 ± 调整。

### Q27：编辑器 AI 和 RAG 问答有什么区别？

| 功能 | 编辑器 AI | RAG 问答 |
| --- | --- | --- |
| 输入 | 当前笔记全文 + 选区 | 用户问题 |
| 是否检索 | 否 | 是（Chroma 检索） |
| 用途 | 润色 / 续写 / 总结 / 翻译 | 从知识库找答案 |
| 接口 | `POST /api/ai/editor/stream` | `POST /api/chat/rag/stream` |
| 自动模型 | 文本处理类默认千问 | 推理/检索类默认 DeepSeek |

### Q28：编辑器 AI 报「内容过长被截断」？

`EditorAIRequest` 不限制 `content` 长度，但 Prompt 装配时会将全文作为 user message 发送给大模型。若超过模型上下文窗口（千问 plus：~30k，DeepSeek-chat：~32k），需自行截断。可在编辑器中「先选中相关段落」再调用 AI 任务。

### Q29：能换其他大模型吗（如 GPT、Claude、文心一言）？

可以。系统使用 OpenAI 兼容协议，只需在管理后台或 `.env` 修改：

- `qwen_base_url` + `qwen_api_key` + `qwen_chat_model`
- `deepseek_base_url` + `deepseek_api_key` + `deepseek_chat_model`

只要目标服务支持 `/chat/completions` + 流式 `data: {...}` 格式即可。模型路由（`model_router.route`）中的关键词策略可能需要根据新模型能力微调。

---

## F. 管理后台

### Q30：管理后台能做什么？

| 模块 | 功能 |
| --- | --- |
| 系统概览 | 用户数 / 管理员数 / 禁用数 / 笔记数 / 文档数 / 存储占用 / 切片总数 / 今日 AI 请求数 |
| 用户管理 | 列表 / 搜索、改角色、改状态、调整配额、重置密码、删除用户 |
| 系统配置 | 24 项核心配置，含项目元信息、RAG 参数、AI Key、配额默认值 |
| 审计日志 | 管理员操作记录（最近 200 条） |

### Q31：修改系统配置后立即生效吗？

- `default_top_k` / `chunk_size` / `chunk_overlap` / `qwen_*` / `deepseek_*` 等**运行时配置** → 立即生效；
- `local_embedding_dim` / `chroma_collection` / `app_name` 等**结构性配置** → 需要重启进程；
- `editable=0` 的配置项 → 后端拒绝在线修改（`PermissionError: 该配置不可在线修改`）。

### Q32：审计日志记录什么？

- `user.update`：管理员修改用户字段；
- `user.password_reset`：管理员重置用户密码；
- `user.delete`：管理员删除用户；
- `system_config.update`：管理员修改某项配置。

> **不记录**普通用户的业务操作（创建笔记、上传文档等）。如需扩展审计范围，修改 `admin_service` 与 `system_config_service` 中的相关方法。

### Q33：如何备份 / 恢复数据？

参见 [DEPLOY.md 第 6 节](DEPLOY.md#6-数据持久化)。最简单方案：

```bash
# 备份
tar -czf backup-$(date +%Y%m%d).tar.gz -C backend data

# 恢复
tar -xzf backup-20260101.tar.gz -C backend
```

> 恢复前需停止后端进程。

---

## G. 性能与限制

### Q34：单机能支撑多少用户？

取决于文档规模与硬件：

| 场景 | 单机用户数 | 说明 |
| --- | ---: | --- |
| 仅笔记 + 编辑器 AI | 50 – 200 | SQLite 写入为主 |
| 含知识库 RAG（< 1 GB 文档） | 30 – 100 | 向量检索 CPU 密集 |
| 含知识库 RAG（1 – 10 GB 文档） | 5 – 20 | 内存与 Chroma 加载 |

> 推荐生产部署：2 核 4 GB 起步；2 核 8 GB 舒适。

### Q35：本地 Hash Embedding 与 sentence-transformers 相比效果如何？

| 维度 | LocalHash | sentence-transformers |
| --- | --- | --- |
| 首次加载 | 0（无需下载） | ~100 MB 模型 |
| 内存 | < 50 MB | 200 – 500 MB |
| 推理速度（单句） | < 1 ms | 10 – 50 ms |
| 语义质量 | 中（依赖词法重合） | 高 |

**毕设 / 演示**：LocalHash 够用，零依赖。
**商业化**：建议替换为 `bge-small-zh-v1.5` 或 `text2vec-base-chinese`，只需继承 `langchain_core.embeddings.Embeddings` 类即可。

### Q36：能支持 GPU 加速 embedding 吗？

当前 LocalHashEmbeddings 纯 CPU。替换为 sentence-transformers 后可自动使用 CUDA（需安装 `torch` 对应版本）。Embedding 与 RAG 检索均可在 GPU 上运行。

### Q37：SQLite 在高并发下可靠吗？

- 项目使用 **WAL 模式** + 单进程 ASGI，默认并发足够；
- 极端场景（> 100 QPS）建议改用 PostgreSQL，替换 `app/db/database.py` 即可（业务代码基于 `aiosqlite`，可平滑迁移到 `asyncpg`）；
- 启用流式接口后，瓶颈通常在模型 API，不在 DB。

### Q38：能横向扩展吗？

可以。FastAPI 实例是无状态的，可多 worker 启动（`uvicorn --workers 4`）。但注意：

- SQLite 文件锁可能成为瓶颈，多 worker 推荐每 worker 独立 `app.db` 或切到 PostgreSQL；
- Chroma 持久化目录是文件系统，多 worker 共享同一目录**安全**（Chroma 内部处理文件锁）；
- SSE 长连接会占用文件描述符，需调高 `ulimit -n`。

---

## H. 部署与安全

### Q39：JWT_SECRET 默认值能用吗？

**绝对不能**。`.env.example` 中的 `change-me-to-a-long-random-secret` 仅供开发。生产环境必须替换为 32 字节以上随机字符串：

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### Q40：管理员密码默认值能用吗？

**不能**。`Admin@123456` 仅供首次启动登录使用。**首次登录后必须修改**。

### Q41：CORS 该怎么配？

`.env` 中 `CORS_ORIGINS` 接受逗号分隔的来源列表：

```env
CORS_ORIGINS=https://notes.example.com,https://www.example.com
```

**不要**配置为 `*`（与 `allow_credentials=True` 冲突，FastAPI 会自动拒绝）。

### Q42：如何启用 HTTPS？

参考 [DEPLOY.md 第 7.3 节](DEPLOY.md#73-https)。最简方案：Let's Encrypt + Nginx。

### Q43：SSE 在 Nginx 后不工作？

必须设置：

```nginx
location /api/ {
    proxy_pass http://127.0.0.1:8000;
    proxy_buffering off;          # 关键
    proxy_cache off;              # 关键
    proxy_read_timeout 600s;      # 长连接超时
    proxy_set_header Connection '';  # 可选，避免 HTTP/1.0
}
```

### Q44：如何升级版本？

1. 停止服务；
2. 备份 `backend/data/`；
3. 拉取新代码 / 解压新版本；
4. `pip install -r requirements.txt`（如依赖有变更）；
5. `pnpm install && pnpm build`（前端，仓库已提供 `pnpm-lock.yaml`，推荐用 pnpm 以保证依赖一致）；
6. 启动服务；
7. 验证 `GET /api/health`。

schema 变更通过 `ALTER TABLE ADD COLUMN` 增量迁移，**不需要**手动迁移脚本。

### Q45：如何回滚？

保留最近 2 个稳定版本的部署目录；如升级后发现异常：

```bash
systemctl stop mmna
rm -rf /opt/mmna/current
ln -s /opt/mmna/v2.0.0 /opt/mmna/current   # 切回旧版本
systemctl start mmna
```

> SQLite / Chroma 数据**不删除**；新版本若做不兼容 schema 变更，回滚后可能报错，请先阅读 release notes。

---

## 其他

### Q46：在哪能看到完整接口文档？

- 后端启动后访问 <http://localhost:8000/docs>（Swagger UI）或 <http://localhost:8000/redoc>（ReDoc）；
- 项目内文档：[API.md](API.md)。

### Q47：项目用的是哪个 License？

见仓库根目录 `LICENSE` 文件。

### Q48：如何联系维护者 / 提 Issue？

见仓库首页的 Issue / Discussion 入口；安全问题请私下联系维护者，**不要**在公开 Issue 提交密钥或漏洞细节。

### Q49：能商用吗？

视许可证条款而定。请阅读 `LICENSE` 文件确认授权范围（如商业使用、署名要求、再分发限制等）。
