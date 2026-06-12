# 更新日志（Changelog）

> 适用项目：Multi Model Notes Agent Professional Edition
> 文档格式遵循 [Keep a Changelog 1.1.0](https://keepachangelog.com/zh-CN/1.1.0/)
> 版本号遵循 [Semantic Versioning 2.0.0](https://semver.org/lang/zh-CN/)

本文件记录项目的所有**用户可见**变更。Bug 修复、优化、文档修订的完整历史可通过 `git log` 查看。

---

## 分类约定

每条变更使用以下分类之一：

| 分类           | 含义                     |
| -------------- | ------------------------ |
| `Added`      | 新增能力                 |
| `Changed`    | 已有能力的变更或优化     |
| `Deprecated` | 即将移除、但仍可用的能力 |
| `Removed`    | 已移除的能力             |
| `Fixed`      | 缺陷修复                 |
| `Security`   | 安全相关修复             |

---

## [Unreleased]

### Added
- 项目文档体系全面重构：基于 C4 模型重写 `ARCHITECTURE.md`；按模块整理 `API.md`；重写 `CONTRIBUTING.md` / `DEPLOY.md` / `FAQ.md` / `RAG 问答怎么使用.md`；规范化 `CHANGELOG.md`。
- 演示测试数据：6 份高质量个人笔记 + 4 份知识库文档 + 10 个代表性测试问题，统一存放于 `test/` 目录。
- README.md 全面重写为专业化、现代化版本（结构化目录、徽章、技术栈表、双平台启动指南）。
- 后端启动脚本 `backend/start-backend.py`：使用 `py -3.12 -m venv .venv` 创建虚拟环境（macOS/Linux 兜底 `python3.12 -m venv`），自动安装依赖、复制 `.env`、启动 `python main.py`。
- 前端启动脚本 `frontend/start-frontend.py`：检测 pnpm → `pnpm i` → `pnpm dev`（如未安装 pnpm 会提示 `npm install -g pnpm`）。

### Changed
- 文档结构对齐实际项目实现（FastAPI + Vue 3 全栈、嵌入式 Chroma、本地 Hash Embedding、双模型自动调度、用户隔离、配额中心、管理后台）。
- 前端构建命令统一为 `pnpm`：README、DEPLOY、CONTRIBUTING、FAQ 中所有 `npm install` / `npm run dev` / `npm run build` 替换为 `pnpm install` / `pnpm dev` / `pnpm build`；推荐安装命令 `npm install -g pnpm`。
- 后端虚拟环境命令统一为 `py -3.12 -m venv .venv`：README、DEPLOY、CONTRIBUTING、FAQ 中所有 `python -m venv` 替换为 `py -3.12 -m venv`（macOS/Linux 兜底为 `python3.12 -m venv`），Python 推荐版本从 3.10+ 提升为 3.12。

---

## [2.0.0] - 2026-06-12

> **Professional Edition** 首发。引入完整的管理后台、配置中心、配额体系、本地降级流式输出与生产级 RAG 优化。

### Added

#### 后端

- **FastAPI 应用骨架**：异步生命周期、CORS、静态文件挂载、OpenAPI 文档（Swagger / ReDoc）。
- **配置中心（system_configs）**：24 项核心配置（项目元信息、RAG 参数、AI Key、配额默认值）通过 `system_config_service` 暴露，启动时从 `.env` 引导，覆盖写 SQLite。
- **认证与权限**：
  - `POST /api/auth/register`、`POST /api/auth/login` 注册登录；
  - `GET /api/auth/me` 获取当前用户与配额使用量；
  - `PUT /api/auth/preferences` 切换语言 / 主题；
  - JWT 鉴权依赖（`get_current_user` / `require_admin`）；
  - PBKDF2-SHA256 密码哈希（120k 轮）。
- **笔记模块**：
  - `GET/POST/PUT/DELETE /api/notes`；
  - `GET /api/notes/usage/summary`；
  - 创建 / 更新自动触发 `note_service.index_note` 写入 Chroma；
  - 删除时同步清理 Chroma 与 RAG 缓存。
- **文档模块**：
  - `GET /api/documents`、`POST /api/documents/upload`（多格式 PDF / Word / MD / TXT）；
  - 后台任务（`BackgroundTasks`）执行 `parse_text_file → split_text → LocalHashEmbeddings → Chroma`；
  - 文档状态机：`uploaded → processing → indexed / failed`。
- **AI / RAG**：
  - `POST /api/chat/rag/stream`：SSE 流式 RAG 问答，先发 `meta` 事件（provider、reason、algorithm、sources）再发 `token` 事件；
  - `POST /api/ai/editor/stream`：编辑器 AI（polish / continue / summarize / translate）；
  - 双模型自动调度（`ModelRouter.route`）；
  - OpenAI 兼容客户端（`httpx` 流式）；
  - 本地降级流式输出（未配置 Key 时）。
- **管理后台**：
  - `GET /api/admin/overview`：用户 / 笔记 / 文档 / 切片 / 今日 AI 请求数；
  - `GET/PUT/POST/DELETE /api/admin/users[/{id}]`：用户管理；
  - `GET /api/admin/configs`、`PUT /api/admin/configs[/{key}]`：系统配置；
  - `GET /api/admin/audit-logs`：审计日志（最近 200 条）。
- **检索模块**：
  - `LocalHashEmbeddings`：字符 1/2/3-gram + 词级 + Hash trick，384 维（默认）；
  - `ChromaStore`：嵌入式 Chroma 封装，按 `user_id` 强隔离；
  - 混合重排：向量得分 × 0.72 + 词法得分 × 0.28；
  - `TTLCache` 进程内缓存（默认 300 秒）。
- **切片器（`splitter`）**：
  - 标题识别（Markdown / 中文章节 / 数字编号）；
  - 段落 + 句号两级切分；
  - 超长段落滑窗；
  - 标题前缀注入（`标题：xxx`）；
  - 归一化前 200 字符去重。
- **工具**：
  - `sse.py`：原生 SSE 事件格式（`event: ... \n data: ... \n\n`）；
  - `file_parser.py`：PDF / Word / Markdown / TXT 分发解析；
  - `text.py`：HTML 标签清理；
  - `cache.py`：内存 TTL 缓存。
- **配额服务（`quota_service`）**：
  - 笔记数 / 文档数 / 存储空间 / 每日 AI 请求数；
  - 管理员豁免每日 AI 配额。

#### 前端

- **Vue 3 + TypeScript + Vite + Pinia + Naive UI + Tiptap + vue-i18n** 全栈脚手架。
- **核心组件**：
  - `App.vue`：Naive UI Provider 注入、中英文 locale、主题切换；
  - `LayoutShell.vue`：三栏布局（侧边栏 + 编辑器 + AI 工作台）+ Resizer；
  - `Sidebar.vue`：笔记 / 文档导航；
  - `EditorPanel.vue`：Tiptap 富文本编辑器，含工具栏、自动保存、AI 入口；
  - `AiPanel.vue`：模式切换（RAG / 编辑器 AI）；
  - `RagChat.vue`：SSE 打字机渲染、检索来源折叠/展开、来源面板背景不透明；
  - `DocumentUploader.vue`：拖拽上传、状态可视化；
  - `AdminDashboard.vue`：系统概览、用户管理、系统配置、审计日志；
  - `ProfileCenter.vue`：个人资料、配额、偏好设置；
  - `HelpDocs.vue`：内置使用文档；
  - `Resizer.vue`：面板宽度拖拽。
- **状态管理（Pinia）**：`auth` / `app` / `notes` / `admin`。
- **API 客户端**：`http.ts` 统一封装 JWT 注入与错误处理；`sse.ts` 解析 SSE 事件流。
- **设计系统**：`style.css` 中定义 CSS 变量（`--bg-app` / `--bg-surface` / `--bg-elevated` / `--text-*` / `--accent` 等），支持亮/暗主题自适应对比度。
- **国际化**：`zh-CN` / `en-US`，主题支持 `light` / `dark` / `system`。

#### 部署

- 一键启动脚本 `start-all.py` / `start-all.bat`。
- systemd / Nginx 配置示例（参见 `docs/DEPLOY.md`）。

### Fixed

- 笔记卡片高度自适应：`.editor-card` 设置 `height: 100% / max-height: 100% / overflow: hidden`，`.editor-content` 设置 `overflow-y: auto`，`.tiptap` 解除 `min-height: calc(100vh - 280px)` 强制高度。
- 检索来源展开后背景透明：`.source-item` 容器增加 `background-color: rgb(var(--bg-elevated))` + `isolation: isolate` 创建独立层叠上下文；深色模式 `--bg-elevated` 提升到 `48 54 76`，增大与 `--bg-surface` 的对比度。
- 宽度切换器优化：紧凑 600px / 标准 760px / 宽屏 960px / 全宽 none，`.editor-card` 增加 `max-width` 平滑过渡。
- TypeScript 错误「类型 `ShallowRef<Editor | undefined>` 上不存在属性 `state`」：将 `editor.state` 替换为 `editor.value.state`。
- 模型路由器对短问题与大文档的统一调度：长输入（> 600 字）默认走 DeepSeek。

### Security

- 密码哈希使用 PBKDF2-SHA256（120k 轮 + 16 字节 salt）；
- JWT 默认 7 天过期，可在 `.env` 中调整；
- 敏感配置项（API Key）在管理后台默认遮蔽（`****`），需 `reveal_secret=true` 明文返回；
- 文档 / 笔记 / 向量索引全部按 `user_id` 强过滤，跨用户访问会被 Chroma 直接拦截。

---

## [1.x] - 历史版本

> 1.x 系列为早期阶段（单 LLM + 基础 RAG），本仓库不再保留其历史提交。

---

## 维护要求

- 每次**用户可见**变更必须进入 `[Unreleased]`。
- 发布版本时，将 `[Unreleased]` 内容迁移到新版本号和日期下，并清空 `[Unreleased]`。
- 破坏性变更（Breaking Change）必须**明确迁移策略**。
- 安全修复应明确影响范围与升级建议，并在 `[Unreleased]` 中用 `Security` 分类单独标记。

## 版本号规则

- **MAJOR**：不兼容的 API / 数据库 schema 变更；
- **MINOR**：向下兼容的新增功能；
- **PATCH**：向下兼容的缺陷修复。

## 发布流程

1. 确认 `main` 分支 CI 全绿；
2. 维护者 Review `[Unreleased]` 条目；
3. 更新 `package.json` / `core/config.py` 中的版本号；
4. 在 `CHANGELOG.md` 顶部生成新版本小节；
5. 打 tag：`git tag -a vX.Y.Z -m "Release vX.Y.Z"`；
6. 推送 tag 与 `main`；
7. 发布 Release Notes（可使用 `git-cliff` / `standard-version` 自动生成）。
