# 贡献指南

> 适用版本：Multi Model Notes Agent Professional Edition v2.0.0
> 适用人群：开发维护者、毕设团队二次开发、新加入贡献者

本指南面向实际项目结构（FastAPI + Vue 3 全栈）编写，覆盖开发环境、代码组织、分支策略、提交规范、PR 流程、编码规范、测试与安全披露。阅读本指南后再开始动代码可以显著减少沟通成本与返工。

---

## 1. 项目概览

项目采用「前后端分离 + 嵌入式本地依赖」架构，**不依赖 Docker、Redis、Qdrant、ElasticSearch 等外部服务**：

- **后端**：`backend/`，Python 3.10+ / FastAPI / SQLAlchemy-free 原生 `aiosqlite` / Chroma 嵌入式向量库 / LangChain Core / OpenAI 兼容客户端。
- **前端**：`frontend/`，Vue 3 + TypeScript + Vite + Pinia + Naive UI + Tiptap + vue-i18n。
- **数据**：`backend/data/`（SQLite 数据库、Chroma 持久化目录、用户上传文件）。
- **文档**：`docs/`（架构、API、部署、FAQ、变更记录、使用教程）。

更多架构细节请阅读 [ARCHITECTURE.md](ARCHITECTURE.md) 与 [API.md](API.md)。

---

## 2. 目录速查

```text
multi-model-notes-agent-professional/
├── backend/                          # FastAPI 后端
│   ├── main.py                       # 进程入口（python main.py）
│   ├── start-backend.py              # 跨平台启动脚本
│   ├── tests_smoke.py                # 冒烟自检脚本
│   ├── requirements.txt
│   ├── .env.example
│   ├── app/
│   │   ├── main.py                   # FastAPI 应用与生命周期
│   │   ├── deps.py                   # 鉴权依赖（get_current_user / require_admin）
│   │   ├── core/                     # 配置、安全、响应封装
│   │   ├── db/                       # SQLite 连接与 schema
│   │   ├── models/                   # Pydantic Schema
│   │   ├── ai/                       # 模型客户端、路由、Prompt
│   │   ├── retrieval/                # 切片、本地 Embedding、Chroma
│   │   ├── services/                 # 业务服务层
│   │   ├── routers/                  # 路由层
│   │   └── utils/                    # 工具（缓存、SSE、文件解析、文本）
│   └── data/                         # 运行时数据（不入库）
├── frontend/                         # Vue 3 前端
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   └── src/
│       ├── main.ts
│       ├── App.vue
│       ├── style.css                 # 全局样式与设计 token
│       ├── api/                      # HTTP 客户端与类型
│       ├── components/               # 业务组件
│       ├── composables/              # 通用组合式函数
│       ├── i18n/                     # 国际化
│       ├── stores/                   # Pinia 状态
│       └── utils/                    # 通用工具
├── docs/                             # 项目文档
├── test/                             # 演示数据（笔记 + 知识库 + 测试题）
├── start-all.py                      # 一键启动前后端
├── start-all.bat / start-all.sh      # 跨平台启动脚本
├── .gitignore
└── README.md
```

---

## 3. 开发环境

### 3.1 后端

| 工具 | 推荐版本 |
| --- | --- |
| Python | **3.12**（推荐）/ 3.11 / 3.10 |
| 操作系统 | Windows 10+ / macOS 12+ / Ubuntu 20.04+ |
| 编辑器 | VS Code（推荐安装 Pylance、Python 扩展） |

#### 🪟 Windows

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python main.py
```

#### 🍎 macOS / 🐧 Linux

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python main.py
```

> 一键脚本（推荐）：`python start-backend.py`（脚本内自动 `py -3.12 -m venv .venv` + 装依赖 + 复制 .env + 启动）。
>
> 后端首次启动会自动创建 SQLite 库、初始化表结构、写入 `system_configs` 默认值、创建管理员账号（`admin / Admin@123456`，请上线前立即修改）。

### 3.2 前端

| 工具 | 推荐版本 |
| --- | --- |
| Node.js | 18 / 20 LTS |
| 包管理器 | **pnpm 8+**（推荐）/ npm / yarn |

> 未安装 pnpm 时可执行 `npm install -g pnpm`。

```powershell
# 一次性安装 pnpm（如未安装）
npm install -g pnpm

cd frontend
pnpm install
pnpm dev
```

> 一键脚本（推荐）：`python start-frontend.py`（脚本内检测 pnpm + `pnpm i` + `pnpm dev`）。

### 3.3 一键启动（推荐）

分别打开两个终端：

```powershell
# 终端 1
cd backend
python start-backend.py
```

```powershell
# 终端 2
cd frontend
python start-frontend.py
```

> 启动顺序：先启后端，**等待 `Application startup complete.`** 再启前端；前端 Vue 通过相对路径 `/api` 走 Vite 代理到后端。

---

## 4. 分支规范

| 分支前缀 | 用途 | 是否允许直接合并到 main |
| --- | --- | --- |
| `main` | 稳定主干，始终保持可发布状态 | — |
| `develop` | 集成分支，特性汇聚 | 否 |
| `feature/<scope>-<topic>` | 新功能（如 `feature/rag-stream-citation`） | 否 |
| `fix/<scope>-<topic>` | 缺陷修复（如 `fix/login-token-expired`） | 否 |
| `docs/<topic>` | 文档变更 | 是（小修） |
| `refactor/<topic>` | 不改变外部行为的重构 | 否 |
| `chore/<topic>` | 工程杂项（依赖、CI、脚本） | 否 |
| `release/<version>` | 发布准备（版本号、CHANGELOG） | 否 |

工作流：

```text
feature/*  →  develop  →  release/*  →  main
                                ↓
                         tag: vX.Y.Z
```

---

## 5. Commit 规范

遵循 [Conventional Commits](https://www.conventionalcommits.org/)，便于自动生成 CHANGELOG。

```text
<type>(<scope>): <subject>

<body>

<footer>
```

**常用 type**：

| 类型 | 用途 |
| --- | --- |
| `feat` | 新功能 |
| `fix` | 缺陷修复 |
| `docs` | 文档变更 |
| `refactor` | 重构（不改变外部行为） |
| `perf` | 性能优化 |
| `test` | 测试相关 |
| `chore` | 工程杂项（依赖、构建、脚本） |
| `ci` | CI/CD 配置 |
| `revert` | 回滚提交 |
| `style` | 格式调整（空格、缩进、引号） |

**scope 示例**：`auth`、`notes`、`documents`、`chat`、`admin`、`rag`、`ui`、`i18n`、`config`、`deps`。

**示例**：

```text
feat(rag): 增加检索来源折叠交互与背景不透明修复
fix(editor): 修复 ShallowRef 类型上访问 state 的 TS 错误
docs(architecture): 基于 C4 模型重写架构文档
refactor(rag): 拆分 RAG 服务与检索模块
chore(deps): 升级 fastapi 至 0.116.0
```

---

## 6. Pull Request 流程

1. **创建分支**：从最新 `main`（或 `develop`）创建 `feature/*` / `fix/*` 分支。
2. **本地检查**：完成代码、测试、文档变更；运行下面的「本地自检」清单。
3. **提交信息**：使用 Conventional Commits 规范，必要时在 body 描述动机与影响。
4. **推送并创建 PR**：在 GitHub/GitLab 创建 Pull Request，模板填写：
   - 变更动机（Why）
   - 实现方案（What & How）
   - 测试结果（Test）
   - 兼容性影响（Breaking change?）
   - 截图 / 录屏（如涉及 UI）
5. **Code Review**：至少 1 名维护者通过；CI 全绿。
6. **合并策略**：默认 Squash Merge；删除源分支。
7. **同步文档**：涉及用户可见行为变化时，必须更新 `docs/CHANGELOG.md` 的 `[Unreleased]`。

---

## 7. 本地自检清单

在提交 PR 之前，请确认以下命令全部通过：

### 7.1 后端

```bash
cd backend
python -m compileall -q .                # 字节码编译（语法检查）
python tests_smoke.py                    # 冒烟测试（健康检查 + 主流程）
```

> `tests_smoke.py` 会检查：
> - `GET /api/health` 200
> - `GET /api/system/public` 200
> - 管理员账号自动引导
> - Chroma 集合初始化
> - SQLite 表结构

### 7.2 前端

```powershell
cd frontend
pnpm install
pnpm build                            # vue-tsc 类型检查 + Vite 构建
```

构建成功表示：
- TypeScript 类型检查通过（vue-tsc）
- Vite 生产构建成功
- 无未解析的导入

### 7.3 端到端体验

启动前后端后，请人工验证以下核心流程：

- [ ] 注册新用户 → 自动登录 → 跳转主界面
- [ ] 创建笔记 → 编辑 → 保存 → 列表中可见
- [ ] 上传 PDF/Word/Markdown → 状态从 `uploaded → processing → indexed`
- [ ] AI 工作台输入问题 → 看到流式回答 + 检索来源
- [ ] 切换亮/暗主题、切换中英文国际化
- [ ] 管理员登录 → 进入管理后台 → 修改某个 system_config → 审计日志记录

---

## 8. 代码规范

### 8.1 后端（Python）

- **类型注解**：所有公共函数必须显式声明参数与返回值类型。
- **命名**：模块 `snake_case`、类 `PascalCase`、函数 `snake_case`、常量 `UPPER_SNAKE_CASE`。
- **服务层**：业务逻辑全部放在 `app/services/`，路由层（`app/routers/`）只做参数解析与响应封装。
- **错误处理**：使用 `fastapi.HTTPException` 抛出业务错误，禁止吞异常；后台任务异常必须写回状态字段（如 `documents.status = 'failed'`）。
- **数据库访问**：通过 `app/db/database.py` 提供的 `db.fetchone / fetchall / execute / execute_many`，禁止在各模块直接打开连接。
- **异步优先**：IO 路径全部 `async/await`；同步阻塞操作放入 `asyncio.to_thread`。
- **配置读取**：运行时可变配置走 `system_config_service.get_value / get_int`；启动期不可变配置走 `app.core.config.settings`。

### 8.2 前端（TypeScript + Vue 3）

- **Composition API + `<script setup lang="ts">`**：禁止使用 Options API。
- **类型安全**：所有 props、emits、store 状态必须显式声明；禁止 `any`（必要时用 `unknown`）。
- **状态管理**：跨组件共享状态放 Pinia store（`src/stores/`）；局部 UI 状态用 `ref` / `reactive`。
- **API 调用**：通过 `src/api/http.ts` 提供的 `request` / `uploadForm`，所有接口类型声明在 `src/api/types.ts`。
- **样式**：优先使用 Tailwind / Naive UI 原子类；复杂样式集中在 `style.css` 或 scoped 样式中。
- **国际化**：所有用户可见文案通过 `vue-i18n` 读取，禁止硬编码中文字符串。

### 8.3 通用

- **单一职责**：一个模块 / 组件只做一件事；超过 500 行考虑拆分。
- **注释**：注释说明「为什么」而非「做什么」；公共 API 必须有 docstring 或 JSDoc。
- **依赖**：新增第三方依赖前请说明用途、许可证、安全影响；优先使用现有生态。

---

## 9. 文档维护规则

| 触发条件 | 更新文件 |
| --- | --- |
| 新增 / 修改 / 删除 API 端点 | `docs/API.md` |
| 架构图、模块依赖、数据流变化 | `docs/ARCHITECTURE.md` |
| 部署步骤、环境变量、脚本变更 | `docs/DEPLOY.md` |
| 用户可见的新功能、参数、限制 | `docs/FAQ.md` + `docs/RAG 问答怎么使用.md` |
| 任何用户可见的变更 | `docs/CHANGELOG.md` 的 `[Unreleased]` |
| 文档清单变化 | `docs/docweaver-manifest.json` |

---

## 10. 安全与披露

请**不要**在公开 Issue 中提交以下信息：

- API Key、数据库密码、JWT 密钥
- 真实用户数据、聊天记录、上传的文档内容
- 可被直接利用的安全漏洞细节（PoC、攻击向量）

安全问题请通过仓库维护者指定的私下渠道（邮件 / 微信 / Telegram）报告。建议在收到后：

1. 维护者 24 小时内确认；
2. 评估严重程度（Critical / High / Medium / Low）；
3. 修复后通过 `CHANGELOG.md` 的 `Security` 分类发布说明与升级建议。

---

## 11. 行为准则

- 尊重每一位贡献者，无论经验、背景与立场。
- 接受建设性批评；聚焦「事」而非「人」。
- 以社区利益优先，避免个人攻击、骚扰、歧视。
- 违反者将由维护者团队视情况警告、禁言或移除协作资格。

---

## 12. 常见贡献场景速查

### 12.1 新增一个 REST 接口

1. 在 `backend/app/models/schemas.py` 定义 Pydantic Model（入参 / 出参）。
2. 在对应 `backend/app/services/<x>_service.py` 实现业务方法。
3. 在 `backend/app/routers/<x>.py` 注册路由，依赖注入 `get_current_user` 或 `require_admin`。
4. 同步更新 `docs/API.md`（请求/响应示例、错误码）。
5. 在 `tests_smoke.py` 补充冒烟断言（可选）。

### 12.2 新增一个 Vue 页面 / 组件

1. 在 `frontend/src/components/` 创建 `.vue` 文件（`<script setup lang="ts">`）。
2. 如需状态，在 `frontend/src/stores/` 新增 Pinia store。
3. 如需新 API 类型，在 `frontend/src/api/types.ts` 补充。
4. 接入 `LayoutShell.vue` 的视图或路由（视具体形态）。
5. 同步更新 `docs/ARCHITECTURE.md`（如影响整体架构）。

### 12.3 修改默认配置项

1. 在 `backend/app/core/config.py` 的 `Settings` 添加字段。
2. 在 `backend/.env.example` 增加同名环境变量。
3. 在 `backend/app/services/system_config_service.py` 的 `DEFAULT_CONFIGS` 添加默认值（category、label、editable、is_secret、is_public）。
4. 文档同步：`docs/DEPLOY.md`（环境变量表）、`docs/API.md`（`/api/admin/configs`）、`docs/CHANGELOG.md`。

---

## 13. 许可证

本项目遵循仓库根目录 `LICENSE` 文件所声明的许可证。提交代码即视为同意按该许可证授权。
