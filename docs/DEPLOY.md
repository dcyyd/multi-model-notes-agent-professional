# 部署与环境配置指南

> 适用版本：Multi Model Notes Agent Professional Edition v2.0.0
> 适用场景：本地开发、毕设演示、小型私有化部署、教学环境

本指南覆盖从零启动到上线运维的全流程。项目以「**零外部服务**」为约束——不依赖 Docker、Redis、Qdrant、ElasticSearch 等独立服务，所有数据持久化在 `backend/data/` 目录内，便于演示、备份与迁移。

---

## 1. 环境矩阵

| 环境 | 用途 | 推荐配置 | 备注 |
| --- | --- | --- | --- |
| Development | 本地开发 | 单机、热更新、调试日志 | 默认环境 |
| Testing | 自动化测试 | CI Runner + 临时 SQLite | 每次 PR 运行 |
| Staging | 预发验证 | 接近生产配置 | 发布前验证 |
| Production | 线上运行 | 反向代理 + 进程守护 + 备份 | 严格变更流程 |

> 对于毕设 / 课程作业场景，**单台 2 核 4 GB 学生机**即可流畅运行整系统。

---

## 2. 系统要求

### 2.1 后端

| 依赖 | 版本要求 | 说明 |
| --- | --- | --- |
| Python | **3.12（推荐）** / 3.11 / 3.10 | 项目脚本使用 `py -3.12 -m venv .venv` |
| 操作系统 | Windows 10+ / macOS 12+ / Ubuntu 20.04+ | 跨平台 |
| 内存 | ≥ 1 GB 可用 | 启动后稳态约 250–400 MB |
| 磁盘 | ≥ 5 GB 可用 | 视上传文档规模而定 |
| 网络 | 可选（仅在使用真实大模型 API 时需要） | 未配置 API Key 也可走本地降级流 |

### 2.2 前端

| 依赖 | 版本要求 | 说明 |
| --- | --- | --- |
| Node.js | 18 / 20 LTS | 22+ 可能与 Vite 6 存在小问题 |
| 包管理器 | **pnpm 8+（推荐）** / npm 9+ / yarn 1.22+ | 仓库同时提供 `package-lock.json` 与 `pnpm-lock.yaml` |
| 浏览器 | Chrome 100+ / Edge 100+ / Firefox 100+ / Safari 15+ | 需要支持 ReadableStream SSE |

### 2.3 完整 Python 依赖清单

| 包 | 用途 |
| --- | --- |
| `fastapi` | Web 框架 |
| `uvicorn[standard]` | ASGI 服务器（含 `httptools` / `websockets`） |
| `pydantic-settings` | 配置管理 |
| `aiosqlite` | 异步 SQLite 驱动 |
| `python-jose[cryptography]` | JWT 签发与校验 |
| `python-multipart` | 文件上传解析 |
| `httpx` | OpenAI 兼容客户端（异步） |
| `chromadb` | 嵌入式向量数据库 |
| `langchain` | LLM 编排（仅少量接口） |
| `langchain-core` | Embeddings 抽象 |
| `pypdf` | PDF 文本抽取 |
| `python-docx` | Word 文本抽取 |
| `email-validator` | 邮箱字段校验 |

---

## 3. 一键启动（推荐）

项目已提供 `backend/start-backend.py` 与 `frontend/start-frontend.py` 一键脚本：

```bash
# 终端 1：后端
cd backend
python start-backend.py        # Windows / macOS / Linux
```

```bash
# 终端 2：前端
cd frontend
python start-frontend.py       # Windows / macOS / Linux
```

这两个脚本会自动完成：

- **后端**：`py -3.12 -m venv .venv`（macOS/Linux 兜底为 `python3.12 -m venv`）→ `pip install -r requirements.txt` → 复制 `.env`（如不存在）→ `python main.py`；
- **前端**：检测 pnpm → `pnpm i` → `pnpm dev`（如未安装 pnpm 会提示 `npm install -g pnpm`）。

启动成功后：

- 后端：<http://localhost:8000>
- 前端：<http://localhost:5173>
- 接口文档：<http://localhost:8000/docs>

> 启动顺序：先启后端，**等待 `Application startup complete.`** 再启前端；前端 Vue 通过相对路径 `/api` 走 Vite 代理到后端。

---

## 4. 手动启动

### 4.1 后端

#### 🪟 Windows

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python main.py
# 默认 http://0.0.0.0:8000
```

#### 🍎 macOS / 🐧 Linux

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python main.py
# 默认 http://0.0.0.0:8000
```

#### 等价命令（任意平台）

```bash
# 通过 uvicorn 直接启动（更细粒度控制）
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

接口自检：

```bash
curl http://localhost:8000/api/health
# {"success": true, "message": "ok", "data": {"status": "running", ...}}
```

OpenAPI 文档：

- Swagger UI：<http://localhost:8000/docs>
- ReDoc：<http://localhost:8000/redoc>

### 4.2 前端

> 推荐使用 **pnpm**（仓库已提供 `pnpm-lock.yaml`）。未安装 pnpm 时可执行 `npm install -g pnpm`。

```powershell
# 一次性安装 pnpm（如未安装）
npm install -g pnpm

# 启动前端
cd frontend
pnpm install
pnpm dev
# 默认 http://localhost:5173
```

> Windows 用户也可使用 `frontend/start-frontend.py` 一键脚本，内部仍调用 `pnpm i` 与 `pnpm dev`。

构建生产产物：

```bash
pnpm build      # 输出到 frontend/dist/（含 vue-tsc 类型检查 + vite build）
pnpm preview    # 本地预览构建产物
```

---

## 5. 环境变量

所有可配置项均提供默认值，生产环境**必须**显式覆盖以下高风险项：

| 变量 | 说明 | 默认值 | 上线必改 |
| --- | --- | --- | --- |
| `APP_NAME` | 展示用项目名 | `Multi Model Notes Agent` | 否 |
| `APP_VERSION` | 展示用版本号 | `2.0.0` | 否 |
| `APP_DESCRIPTION` | 展示用描述 | `多模型智能协作笔记系统` | 否 |
| `API_PREFIX` | 接口前缀 | `/api` | 否 |
| `ENV` | 运行环境标识 | `dev` | 是（建议 `prod`） |
| `DATABASE_URL` | SQLite 路径 | `sqlite:///./data/app.db` | 否 |
| `STORAGE_DIR` | 数据根目录 | `./data` | 否 |
| `UPLOAD_DIR` | 上传文件目录 | `./data/uploads` | 否 |
| `CHROMA_DIR` | 向量库持久化目录 | `./data/chroma` | 否 |
| `CHROMA_COLLECTION` | 向量集合名 | `private_notes` | 否 |
| `CORS_ORIGINS` | 允许跨域来源（逗号分隔） | `http://localhost:5173,http://127.0.0.1:5173` | 是（部署到域名时） |
| `JWT_SECRET` | JWT 签名密钥 | `change-me-to-a-long-random-secret` | **是**（必须随机长串） |
| `JWT_EXPIRE_MINUTES` | Token 有效期 | `10080`（7 天） | 是（按安全策略） |
| `ADMIN_USERNAME` | 初始管理员账号 | `admin` | 是 |
| `ADMIN_EMAIL` | 初始管理员邮箱 | `admin@example.com` | 是 |
| `ADMIN_PASSWORD` | 初始管理员密码 | `Admin@123456` | **是**（首次启动后必须改） |
| `DEFAULT_USER_STORAGE_MB` | 新用户默认空间 | `512` | 否 |
| `DEFAULT_USER_NOTE_QUOTA` | 新用户默认笔记数 | `200` | 否 |
| `DEFAULT_USER_DOCUMENT_QUOTA` | 新用户默认文档数 | `100` | 否 |
| `DEFAULT_USER_AI_DAILY_QUOTA` | 新用户每日 AI 请求数 | `300` | 否 |
| `MAX_UPLOAD_FILE_MB` | 单文件上限 | `50` | 否 |
| `QWEN_API_KEY` | 通义千问 API Key | 空 | 是（启用真实模型时） |
| `QWEN_BASE_URL` | 通义千问 Base URL | `https://dashscope.aliyuncs.com/compatible-mode/v1` | 否 |
| `QWEN_CHAT_MODEL` | 通义千问模型名 | `qwen-plus` | 否 |
| `DEEPSEEK_API_KEY` | DeepSeek API Key | 空 | 是（启用真实模型时） |
| `DEEPSEEK_BASE_URL` | DeepSeek Base URL | `https://api.deepseek.com` | 否 |
| `DEEPSEEK_CHAT_MODEL` | DeepSeek 模型名 | `deepseek-chat` | 否 |
| `DEFAULT_TOP_K` | RAG 检索 Top-K | `5` | 否 |
| `CHUNK_SIZE` | 切片长度 | `800` | 否 |
| `CHUNK_OVERLAP` | 切片重叠 | `120` | 否 |
| `LOCAL_EMBEDDING_DIM` | 本地向量维度 | `384` | 否 |
| `CACHE_TTL_SECONDS` | 检索缓存 TTL | `300` | 否 |
| `SUPPORTED_LANGUAGES` | 支持语言列表 | `zh-CN,en-US` | 否 |
| `SUPPORTED_THEMES` | 支持主题列表 | `light,dark,system` | 否 |

> `ADMIN_PASSWORD` 等运行时配置也可以通过管理后台 → 系统配置修改。修改后立即生效，**不写回 `.env`**。

---

## 6. 数据持久化

```text
backend/
└── data/
    ├── app.db                    # SQLite 数据库
    ├── chroma/                   # Chroma 持久化（HNSW + sqlite）
    │   ├── chroma.sqlite3
    │   └── <uuid>/
    │       ├── data_level0.bin
    │       ├── header.bin
    │       ├── index_metadata.pickle
    │       ├── length.bin
    │       └── link_lists.bin
    └── uploads/
        └── user_<id>/            # 按 user_id 强隔离
            ├── <uuid>.pdf
            ├── <uuid>.docx
            └── ...
```

### 6.1 备份策略

需要备份的目录：

| 目录 | 必要性 | 频率建议 |
| --- | --- | --- |
| `backend/data/app.db` | **必备份** | 每日全量 + 1 小时增量（WAL） |
| `backend/data/chroma/` | **必备份** | 每日全量（向量库重建耗时） |
| `backend/data/uploads/` | **必备份** | 每日全量 |

推荐备份脚本（Linux/macOS）：

```bash
#!/usr/bin/env bash
set -e
DATE=$(date +%Y%m%d-%H%M%S)
tar -czf "backups/backup-${DATE}.tar.gz" -C backend data
# 保留最近 14 天
find backups -name 'backup-*.tar.gz' -mtime +14 -delete
```

> 备份前**停止写入**（`SIGSTOP` uvicorn 或停止服务）；SQLite WAL 模式下，恢复后可执行 `PRAGMA wal_checkpoint(TRUNCATE)`。

### 6.2 迁移 / 复制

只需打包 `backend/data/` 整个目录并在新机器解压，**无需任何数据库迁移**（schema 由代码自动初始化）。如需切换存储位置：

1. 停止服务；
2. 移动 `backend/data/` 到新位置；
3. 更新 `backend/.env` 中 `STORAGE_DIR` / `DATABASE_URL` / `UPLOAD_DIR` / `CHROMA_DIR`；
4. 重新启动。

---

## 7. 生产部署

### 7.1 进程守护（Linux / macOS）

`/etc/systemd/system/mmna.service`：

```ini
[Unit]
Description=Multi Model Notes Agent Backend
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/mmna/backend
Environment="PATH=/opt/mmna/backend/.venv/bin"
EnvironmentFile=/opt/mmna/backend/.env
ExecStart=/opt/mmna/backend/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

启用：

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now mmna
sudo journalctl -u mmna -f
```

### 7.2 反向代理（Nginx）

```nginx
server {
    listen 80;
    server_name notes.example.com;

    client_max_body_size 60M;       # 大于 MAX_UPLOAD_FILE_MB

    # 前端
    location / {
        root /opt/mmna/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # 静态上传文件
    location /uploads/ {
        alias /opt/mmna/backend/data/uploads/;
        expires 7d;
    }

    # 后端 API
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # SSE 必须禁用缓冲
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 600s;
    }
}
```

> 必须为 `/api/chat/*` 与 `/api/ai/*` 关闭 `proxy_buffering`，否则 SSE 打字机效果会聚合成块。

### 7.3 HTTPS

推荐使用 Let's Encrypt：

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d notes.example.com
```

### 7.4 前端构建产物托管

```bash
cd frontend
pnpm install
pnpm build
# 将 dist/ 同步到 /opt/mmna/frontend/dist
```

也可以选择「前后端同源」部署（仅暴露 80/443），由 Nginx 反代 `/api/`。

---

## 8. 健康检查与监控

### 8.1 健康检查端点

```bash
curl -s http://localhost:8000/api/health
```

```json
{ "success": true, "message": "ok", "data": { "status": "running", "message": "Hello Multi Model Notes Agent" } }
```

Nginx upstream 健康检查：

```nginx
location /api/health {
    proxy_pass http://127.0.0.1:8000;
    access_log off;
}
```

### 8.2 关键指标（建议接入 Prometheus / Grafana）

- 后端进程：CPU、内存、句柄数
- 业务：`/api/admin/overview` 提供用户数、笔记数、文档数、向量切片总数、今日 AI 请求数
- 数据库：`backend/data/app.db` 大小、`backend/data/chroma/` 大小
- 错误率：FastAPI 异常日志（`stderr`）

### 8.3 日志

- 后端：默认 `INFO` 级别输出到 stdout；生产建议 `LOG_LEVEL=WARNING`（待配置中心支持）。
- 前端：浏览器 DevTools → Network / Console。

---

## 9. 升级与回滚

### 9.1 升级步骤

1. 停止后端服务（`systemctl stop mmna`）。
2. 备份 `backend/data/`。
3. 拉取新代码：`git pull` 或下载 release 包。
4. 安装新依赖：`pip install -r requirements.txt`、`pnpm install && pnpm build`。
5. 启动后端：`systemctl start mmna`。
6. 验证：`curl /api/health`、登录后台、检查 `system_configs` 是否有新配置项。
7. 同步前端构建产物。

### 9.2 回滚策略

- 保留最近 2 个稳定版本的部署产物（后端代码 + 前端 `dist/`）。
- 数据库 schema 变更需**前向兼容**或**可回滚**：当前实现使用 `IF NOT EXISTS` 建表与 `ALTER TABLE ADD COLUMN` 增量迁移，不删除列即可双向兼容。
- 一旦升级到不兼容版本，必须保留旧版本代码目录以便回滚。

---

## 10. 运维检查清单

部署 / 上线前请逐项确认：

- [ ] `.env` 中 `JWT_SECRET` 已改为随机长串
- [ ] `.env` 中 `ADMIN_PASSWORD` 已改为强密码
- [ ] `.env` 中 `CORS_ORIGINS` 已改为实际域名
- [ ] `MAX_UPLOAD_FILE_MB` 与 Nginx `client_max_body_size` 一致
- [ ] Nginx `proxy_buffering off` 已配置（SSE）
- [ ] 反向代理已启用 HTTPS
- [ ] `backend/data/` 已加入自动备份
- [ ] 进程守护（systemd / supervisor）已配置
- [ ] 健康检查端点可达
- [ ] 管理员已登录并修改默认密码
- [ ] 关键 API Key 已配置（`QWEN_API_KEY` / `DEEPSEEK_API_KEY`），或接受本地降级输出
- [ ] 文档同步更新（CHANGELOG / API.md / DEPLOY.md）

---

## 11. 常见部署问题

### Q：SQLite 需要单独安装吗？

不需要。Python 自带 SQLite 支持，项目使用 `aiosqlite` 异步访问本地 `.db` 文件。

### Q：Chroma 需要单独启动吗？

不需要。本项目使用嵌入式 Chroma，持久化目录为 `backend/data/chroma`，随应用启动自动初始化。

### Q：为什么没配置 API Key 也能回答？

为了便于离线演示，未配置 `QWEN_API_KEY` / `DEEPSEEK_API_KEY` 时，系统会走本地降级流式输出（仍保留 SSE 打字机效果与「基于私有知识」Prompt 约束）。配置 Key 后自动切换为真实模型流式回答。

### Q：管理后台修改 `.env` 吗？

不修改磁盘 `.env`。管理后台将运行时配置写入 SQLite 的 `system_configs` 表，启动时把 `.env` 作为初始默认值导入配置中心；用户可在线编辑、隐藏、标记为公开/私有。

### Q：磁盘占满怎么办？

1. 管理员在「系统概览」查看存储占用；
2. 缩减用户 `storage_quota_mb` 或要求用户清理大文档；
3. 后端文件存储按 `user_<id>/` 隔离，可按目录单独归档。
