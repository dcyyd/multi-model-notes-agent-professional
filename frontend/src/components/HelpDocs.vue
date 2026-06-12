<script setup lang="ts">
import { computed, ref, onMounted, onBeforeUnmount } from 'vue'

const emit = defineEmits<{ (e: 'close'): void }>()

// ========== 文档内容定义 ==========
type DocCategory = 'getting-started' | 'editor' | 'ai' | 'admin' | 'shortcuts' | 'faq'
type DocItem = { id: string; title: string; category: DocCategory; body: string }
type DocSection = { id: DocCategory; title: string; icon: string; items: DocItem[] }

const sections: DocSection[] = [
  {
    id: 'getting-started',
    title: '快速入门',
    icon: '🚀',
    items: [
      {
        id: 'gs-1',
        title: '什么是 Multi Model Notes Agent',
        category: 'getting-started',
        body: `Multi Model Notes Agent 是一款基于 Next.js 15 + Vue 3 构建的企业级 AI 笔记应用，融合双模型路由（DashScope 通义千问 / DeepSeek）、结构化文档解析、本地向量库（Chroma）、用户级 RBAC、操作审计与可视化运营看板。

**核心特性：**
- 双模型支持：DashScope（千问）与 DeepSeek 双 AI 提供商
- 用户管理：注册、登录、权限控制
- 会话管理：创建、删除、导出（JSON / CSV）
- 操作审计：完整操作日志记录
- 数据统计：API 使用量、活跃度可视化
- 动态配置：运行时热更新
- 监控追踪：OpenTelemetry 接入`
      },
      {
        id: 'gs-2',
        title: '首次使用指南',
        category: 'getting-started',
        body: `**第 1 步：登录账号**
使用管理员分配的用户名和密码登录系统。

**第 2 步：创建第一条笔记**
点击左侧"新建笔记"按钮（或按 ⌘N），即可开始编辑。

**第 3 步：上传文档（可选）**
点击左下角"文档"折叠区，将 PDF / Markdown / TXT 文件拖入或点击上传，系统会自动切片并写入本地向量库。

**第 4 步：与 AI 对话**
打开右侧 AI 面板，选择 RAG 模式即可基于您的知识库进行问答。`
      },
      {
        id: 'gs-3',
        title: '界面布局说明',
        category: 'getting-started',
        body: `工作区分为三大区域：
- **左侧栏**：笔记列表、搜索过滤、文档上传
- **中间编辑区**：富文本编辑器、工具栏、AI 任务按钮
- **右侧 AI 面板**：RAG 对话、智能体配置

**侧栏折叠：**
- 拖拽中间分隔条可调整宽度（220-380px / 300-560px）
- 双击分隔条或悬浮点击"折叠"按钮可收起
- 折叠后仅在视口边缘保留一个浮动的"展开"按钮
- 状态自动保存到 localStorage，刷新后保持`
      }
    ]
  },
  {
    id: 'editor',
    title: '编辑器使用',
    icon: '✍️',
    items: [
      {
        id: 'ed-1',
        title: '编辑器基础操作',
        category: 'editor',
        body: `编辑器基于 Tiptap 构建，提供现代富文本体验。

**工具栏分组：**
- 撤销 / 重做
- 标题（H1 / H2 / H3）
- 行内格式：加粗、斜体、删除线、行内代码
- 块级：引用、无序列表、有序列表、代码块、分割线

**视图控制：**
- 字号缩放（85% - 120%）
- 宽度切换：紧凑 640px / 标准 860px / **宽屏 1080px**（默认）/ 全宽铺满
- 专注模式（⌘⇧F）：隐藏工具栏与状态栏，最大化阅读区`
      },
      {
        id: 'ed-2',
        title: 'AI 任务快捷操作',
        category: 'editor',
        body: `编辑器顶部提供 4 个 AI 任务按钮：

| 任务 | 行为 |
|------|------|
| **润色** | 改写选区或全文，提升表达流畅度 |
| **续写** | 在光标位置流式续写 |
| **总结** | 提取要点，生成摘要 |
| **翻译** | 翻译为指定语言（默认英文） |

结果会显示在编辑器底部，支持一键插入正文。`
      },
      {
        id: 'ed-3',
        title: '导出与导入',
        category: 'editor',
        body: `**支持导出格式：**
- 📝 Markdown
- 🌐 HTML
- 📄 纯文本（TXT）

点击工具栏"下载"按钮即可导出当前笔记。`
      }
    ]
  },
  {
    id: 'ai',
    title: 'AI 与 RAG',
    icon: '🤖',
    items: [
      {
        id: 'ai-1',
        title: 'RAG 算法链路',
        category: 'ai',
        body: `专业化 RAG（Retrieval-Augmented Generation）链路：

**处理流程：**
1. 文档解析 → 支持 PDF / Markdown / TXT
2. 结构化切片 → 按段落 + 标题智能分块
3. Embedding → 本地 Hash + N-gram 向量化
4. 存储 → 写入 Chroma（按 user_id 过滤）
5. 检索 → 用户级向量召回
6. 重排 → 词法 + 语义重排序
7. 生成 → DeepSeek / Qwen SSE 流式回答`
      },
      {
        id: 'ai-2',
        title: '模型选择策略',
        category: 'ai',
        body: `系统使用智能路由器自动选择最适合的模型：

- **简单文本任务** → 默认通义千问 DashScope（响应快）
- **RAG / 推理任务** → 默认 DeepSeek（推理强）

管理员可在"管理后台 → 动态配置"中调整模型路由策略和 RAG 参数（top-k、温度、块大小等）。`
      },
      {
        id: 'ai-3',
        title: 'RAG 使用技巧',
        category: 'ai',
        body: `**提升回答质量的建议：**

1. **先上传相关文档**：确保知识库中有与问题相关的内容
2. **问题具体化**：避免过于宽泛的提问
3. **使用引用片段**：RAG 模式支持显示引用源
4. **多轮对话**：可以基于前文继续追问
5. **调整温度**：管理员可调低温度提升准确性`
      }
    ]
  },
  {
    id: 'admin',
    title: '管理后台',
    icon: '🛠️',
    items: [
      {
        id: 'ad-1',
        title: '管理后台概览',
        category: 'admin',
        body: `管理员可点击顶栏"管理后台"进入 Operations Console。

**核心能力：**
- 📊 系统总览：用户数、笔记数、存储用量、API 请求
- 👥 用户管理：增删改、状态切换、配额调整
- ⚙️ 系统配置：模型路由、RAG 参数、品牌信息
- 📈 审计日志：完整操作追踪`
      },
      {
        id: 'ad-2',
        title: 'RBAC 权限体系',
        category: 'admin',
        body: `**角色层级：**
- \`admin\` → 完整后台访问、用户管理
- \`user\` → 标准笔记功能

**字段级权限：**
- 管理员可读取 / 修改存储配额
- 用户的笔记与文档彼此隔离（user_id 过滤）`
      }
    ]
  },
  {
    id: 'shortcuts',
    title: '快捷键',
    icon: '⌨️',
    items: [
      {
        id: 'sk-1',
        title: '全局快捷键',
        category: 'shortcuts',
        body: `| 快捷键 | 行为 |
|--------|------|
| **⌘N / Ctrl+N** | 新建笔记 |
| **⌘S / Ctrl+S** | 立即保存 |
| **⌘⇧F / Ctrl+Shift+F** | 切换专注模式 |
| **Esc** | 退出专注模式 / 关闭对话框 |`
      },
      {
        id: 'sk-2',
        title: '编辑器内快捷键',
        category: 'shortcuts',
        body: `| 快捷键 | 行为 |
|--------|------|
| **⌘B / Ctrl+B** | 加粗 |
| **⌘I / Ctrl+I** | 斜体 |
| **⌘Z / Ctrl+Z** | 撤销 |
| **⌘⇧Z / Ctrl+Shift+Z** | 重做 |
| **# + 空格** | 转换为标题 |
| **\` + 文本 + \`** | 行内代码 |
| **> + 空格** | 引用 |
| **- + 空格** | 无序列表 |
| **1. + 空格** | 有序列表 |
| **\`\`\` + 空格** | 代码块 |`
      }
    ]
  },
  {
    id: 'faq',
    title: '常见问题',
    icon: '❓',
    items: [
      {
        id: 'faq-1',
        title: '数据是否安全？',
        category: 'faq',
        body: `所有笔记和文档按 user_id 隔离存储，AI 模型仅能检索当前用户的知识片段。后端使用 RBAC 权限控制，操作日志完整审计。`
      },
      {
        id: 'faq-2',
        title: '如何提升 RAG 准确性？',
        category: 'faq',
        body: `1. 上传高质量相关文档
2. 问题描述具体
3. 在管理后台调低温度参数
4. 增加 top-k 检索数量
5. 使用 RAG 模式而非通用对话`
      },
      {
        id: 'faq-3',
        title: '侧栏状态会自动保存吗？',
        category: 'faq',
        body: `是的。侧栏的折叠 / 展开状态、宽度调整都会自动持久化到 localStorage，下次打开或刷新页面后保持一致。`
      }
    ]
  }
]

// ========== 搜索 / 导航 ==========
const search = ref('')
const activeCategory = ref<DocCategory>('getting-started')
const activeItemId = ref<string>(sections[0].items[0].id)

const flatItems = computed(() => sections.flatMap(s => s.items))

// 搜索匹配
const searchResults = computed(() => {
  const q = search.value.trim().toLowerCase()
  if (!q) return []
  return flatItems.value.filter(item =>
    item.title.toLowerCase().includes(q) || item.body.toLowerCase().includes(q)
  )
})

const isSearching = computed(() => search.value.trim().length > 0)

// 截取 body 的搜索摘要
function snippet(body: string, q: string, len = 90): string {
  if (!q) return body.slice(0, len) + (body.length > len ? '…' : '')
  const idx = body.toLowerCase().indexOf(q.toLowerCase())
  if (idx < 0) return body.slice(0, len) + '…'
  const start = Math.max(0, idx - 30)
  const end = Math.min(body.length, idx + q.length + 60)
  return (start > 0 ? '…' : '') + body.slice(start, end) + (end < body.length ? '…' : '')
}

function highlight(text: string, q: string): string {
  if (!q) return text
  const re = new RegExp(`(${q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi')
  return text.replace(re, '<mark>$1</mark>')
}

function selectItem(item: DocItem) {
  activeItemId.value = item.id
  activeCategory.value = item.category
  search.value = ''
}

function selectCategory(cat: DocCategory) {
  activeCategory.value = cat
  const first = sections.find(s => s.id === cat)?.items[0]
  if (first) activeItemId.value = first.id
}

const activeItem = computed(() => flatItems.value.find(i => i.id === activeItemId.value) || flatItems.value[0])

// ESC 关闭
function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    if (isSearching.value) {
      search.value = ''
    } else {
      emit('close')
    }
  }
}

onMounted(() => {
  window.addEventListener('keydown', onKey)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKey)
})
</script>

<template>
  <transition
    enter-active-class="transition-opacity duration-200"
    enter-from-class="opacity-0"
    enter-to-class="opacity-100"
    leave-active-class="transition-opacity duration-150"
    leave-from-class="opacity-100"
    leave-to-class="opacity-0"
  >
    <div class="docs-overlay" @click.self="emit('close')">
      <div class="docs-modal" role="dialog" aria-modal="true" aria-label="帮助文档">
        <!-- Header -->
        <header class="docs-header">
          <div class="flex items-center gap-2.5 min-w-0 flex-1">
            <div class="docs-header-icon">📖</div>
            <div class="min-w-0">
              <h2 class="text-[1rem] font-bold text-[rgb(var(--text-primary))] truncate">帮助文档</h2>
              <p class="text-[0.65rem] text-[rgb(var(--text-muted))] truncate">快速查找功能、技巧与常见问题</p>
            </div>
          </div>
          <div class="docs-search">
            <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="text-[rgb(var(--text-muted))]">
              <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
            </svg>
            <input
              v-model="search"
              type="text"
              placeholder="搜索文档..."
              class="docs-search-input"
            />
            <kbd v-if="!isSearching" class="docs-kbd">Esc</kbd>
            <button v-else class="docs-clear" @click="search = ''" title="清空">×</button>
          </div>
          <button class="docs-close" title="关闭 (Esc)" @click="emit('close')">
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
              <path d="M18 6L6 18M6 6l12 12" />
            </svg>
          </button>
        </header>

        <!-- Body -->
        <div class="docs-body">
          <!-- Left sidebar: category nav -->
          <aside class="docs-side">
            <div v-for="sec in sections" :key="sec.id" class="docs-cat-group">
              <button
                class="docs-cat"
                :class="{ 'is-active': !isSearching && activeCategory === sec.id }"
                @click="selectCategory(sec.id)"
              >
                <span class="docs-cat-icon">{{ sec.icon }}</span>
                <span class="docs-cat-title">{{ sec.title }}</span>
                <span class="docs-cat-count">{{ sec.items.length }}</span>
              </button>
              <ul v-if="!isSearching" class="docs-sublist">
                <li
                  v-for="item in sec.items"
                  :key="item.id"
                  class="docs-subitem"
                  :class="{ 'is-active': activeItemId === item.id }"
                  @click="selectItem(item)"
                >
                  {{ item.title }}
                </li>
              </ul>
            </div>
          </aside>

          <!-- Content -->
          <div class="docs-content">
            <!-- 搜索结果列表 -->
            <template v-if="isSearching">
              <h3 class="docs-content-title">
                搜索结果 <span class="docs-content-count">{{ searchResults.length }}</span>
              </h3>
              <div v-if="!searchResults.length" class="docs-empty">
                <div class="docs-empty-icon">🔍</div>
                <p>未找到与 "{{ search }}" 相关的文档</p>
              </div>
              <ul v-else class="docs-result-list">
                <li
                  v-for="item in searchResults"
                  :key="item.id"
                  class="docs-result-item"
                  @click="selectItem(item)"
                >
                  <h4 class="docs-result-title" v-html="highlight(item.title, search)"></h4>
                  <p class="docs-result-snippet" v-html="highlight(snippet(item.body, search), search)"></p>
                  <span class="docs-result-cat">
                    {{ sections.find(s => s.id === item.category)?.icon }}
                    {{ sections.find(s => s.id === item.category)?.title }}
                  </span>
                </li>
              </ul>
            </template>

            <!-- 文档详情 -->
            <template v-else>
              <article class="docs-article" :key="activeItem.id">
                <nav class="docs-breadcrumb">
                  <span>{{ sections.find(s => s.id === activeItem.category)?.title }}</span>
                  <span class="docs-breadcrumb-sep">/</span>
                  <span class="docs-breadcrumb-current">{{ activeItem.title }}</span>
                </nav>
                <h1 class="docs-article-title">{{ activeItem.title }}</h1>
                <div class="docs-article-body">
                  <pre class="docs-article-pre">{{ activeItem.body }}</pre>
                </div>
                <div class="docs-article-footer">
                  <p class="text-[0.7rem] text-[rgb(var(--text-muted))]">没找到答案？尝试在搜索框中输入关键词。</p>
                </div>
              </article>
            </template>
          </div>
        </div>
      </div>
    </div>
  </transition>
</template>

<style scoped>
.docs-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.6);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  z-index: 110;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
  animation: docsFadeIn 0.2s ease-out;
}

@keyframes docsFadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.docs-modal {
  width: 100%;
  max-width: 1080px;
  height: min(720px, calc(100vh - 2rem));
  background: rgb(var(--bg-elevated));
  border-radius: 16px;
  border: 1px solid rgb(var(--border-default));
  box-shadow: 0 32px 80px -8px rgba(0, 0, 0, 0.5);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  animation: docsScaleIn 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes docsScaleIn {
  from { opacity: 0; transform: scale(0.95) translateY(8px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}

.docs-header {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1rem 1.25rem;
  border-bottom: 1px solid rgb(var(--border-subtle));
  background: linear-gradient(180deg, rgb(var(--brand-500) / 0.05), transparent);
  flex-shrink: 0;
}

.docs-header-icon {
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.15rem;
  background: rgb(var(--bg-muted));
  border-radius: 10px;
  border: 1px solid rgb(var(--border-subtle));
  flex-shrink: 0;
}

.docs-search {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0 0.5rem 0 0.75rem;
  height: 36px;
  background: rgb(var(--bg-muted));
  border: 1px solid rgb(var(--border-subtle));
  border-radius: 10px;
  width: 280px;
  transition: all 0.18s var(--ease-out);
}

.docs-search:focus-within {
  border-color: rgb(var(--brand-500) / 0.5);
  background: rgb(var(--bg-elevated));
  box-shadow: 0 0 0 3px rgb(var(--brand-500) / 0.12);
}

.docs-search-input {
  flex: 1;
  background: transparent;
  border: 0;
  outline: 0;
  color: rgb(var(--text-primary));
  font-size: 0.82rem;
  min-width: 0;
}

.docs-search-input::placeholder { color: rgb(var(--text-muted)); }

.docs-kbd {
  font-size: 0.6rem;
  font-family: 'SF Mono', monospace;
  font-weight: 600;
  padding: 2px 5px;
  border-radius: 4px;
  background: rgb(var(--bg-elevated));
  color: rgb(var(--text-muted));
  border: 1px solid rgb(var(--border-subtle));
}

.docs-clear {
  width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgb(var(--bg-elevated));
  border: 0;
  border-radius: 4px;
  color: rgb(var(--text-muted));
  font-size: 0.9rem;
  cursor: pointer;
  line-height: 1;
}

.docs-clear:hover { color: rgb(var(--text-primary)); }

.docs-close {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: 1px solid rgb(var(--border-subtle));
  border-radius: 8px;
  color: rgb(var(--text-secondary));
  cursor: pointer;
  transition: all 0.18s var(--ease-out);
  flex-shrink: 0;
}

.docs-close:hover {
  background: rgb(var(--bg-muted));
  color: rgb(var(--text-primary));
  transform: rotate(90deg);
}

.docs-body {
  display: flex;
  flex: 1;
  min-height: 0;
}

.docs-side {
  width: 240px;
  border-right: 1px solid rgb(var(--border-subtle));
  overflow-y: auto;
  padding: 0.75rem;
  background: rgb(var(--bg-surface));
  flex-shrink: 0;
}

.docs-cat-group {
  margin-bottom: 0.35rem;
}

.docs-cat {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  width: 100%;
  padding: 0.55rem 0.7rem;
  background: transparent;
  border: 0;
  border-radius: 8px;
  font-size: 0.78rem;
  font-weight: 600;
  color: rgb(var(--text-primary));
  cursor: pointer;
  transition: all 0.15s var(--ease-out);
  text-align: left;
}

.docs-cat:hover {
  background: rgb(var(--bg-muted));
}

.docs-cat.is-active {
  background: rgb(var(--brand-500) / 0.12);
  color: rgb(var(--brand-700));
}

:global(.dark) .docs-cat.is-active {
  color: rgb(var(--brand-300));
  background: rgb(var(--brand-500) / 0.18);
}

.docs-cat-icon { font-size: 0.95rem; }
.docs-cat-title { flex: 1; }
.docs-cat-count {
  font-size: 0.6rem;
  font-family: 'SF Mono', monospace;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 999px;
  background: rgb(var(--bg-elevated));
  color: rgb(var(--text-muted));
  border: 1px solid rgb(var(--border-subtle));
}

.docs-cat.is-active .docs-cat-count {
  background: rgb(var(--brand-500));
  color: white;
  border-color: transparent;
}

.docs-sublist {
  list-style: none;
  padding: 0;
  margin: 0.15rem 0 0.35rem 0;
  border-left: 1px dashed rgb(var(--border-subtle));
  margin-left: 1.1rem;
  padding-left: 0.5rem;
}

.docs-subitem {
  padding: 0.4rem 0.65rem;
  font-size: 0.72rem;
  color: rgb(var(--text-secondary));
  cursor: pointer;
  border-radius: 6px;
  transition: all 0.15s var(--ease-out);
  margin: 1px 0;
}

.docs-subitem:hover {
  background: rgb(var(--bg-muted));
  color: rgb(var(--text-primary));
}

.docs-subitem.is-active {
  background: rgb(var(--brand-500) / 0.1);
  color: rgb(var(--brand-700));
  font-weight: 500;
}

:global(.dark) .docs-subitem.is-active {
  color: rgb(var(--brand-300));
}

.docs-content {
  flex: 1;
  overflow-y: auto;
  padding: 1.75rem 2.25rem;
  min-width: 0;
}

.docs-content-title {
  font-size: 1.05rem;
  font-weight: 700;
  color: rgb(var(--text-primary));
  margin: 0 0 1.25rem;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.docs-content-count {
  font-size: 0.7rem;
  font-weight: 600;
  font-family: 'SF Mono', monospace;
  padding: 2px 8px;
  border-radius: 999px;
  background: rgb(var(--brand-500) / 0.1);
  color: rgb(var(--brand-700));
}

.docs-empty {
  text-align: center;
  padding: 4rem 1rem;
  color: rgb(var(--text-muted));
}

.docs-empty-icon {
  font-size: 2.5rem;
  margin-bottom: 0.5rem;
  opacity: 0.5;
}

.docs-result-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.docs-result-item {
  padding: 0.9rem 1.1rem;
  background: rgb(var(--bg-muted) / 0.5);
  border: 1px solid rgb(var(--border-subtle));
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.15s var(--ease-out);
}

.docs-result-item:hover {
  background: rgb(var(--bg-muted));
  border-color: rgb(var(--brand-500) / 0.3);
  transform: translateX(2px);
}

.docs-result-title {
  font-size: 0.9rem;
  font-weight: 600;
  color: rgb(var(--text-primary));
  margin: 0 0 0.35rem;
}

.docs-result-title :deep(mark),
.docs-result-snippet :deep(mark) {
  background: rgb(var(--brand-500) / 0.25);
  color: rgb(var(--brand-700));
  padding: 0 2px;
  border-radius: 3px;
}

:global(.dark) .docs-result-title :deep(mark),
:global(.dark) .docs-result-snippet :deep(mark) {
  color: rgb(var(--brand-300));
}

.docs-result-snippet {
  font-size: 0.75rem;
  color: rgb(var(--text-secondary));
  margin: 0 0 0.5rem;
  line-height: 1.5;
}

.docs-result-cat {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  font-size: 0.65rem;
  font-weight: 500;
  color: rgb(var(--text-muted));
  padding: 2px 8px;
  background: rgb(var(--bg-elevated));
  border: 1px solid rgb(var(--border-subtle));
  border-radius: 999px;
}

.docs-article {
  max-width: 720px;
}

.docs-breadcrumb {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.7rem;
  color: rgb(var(--text-muted));
  margin-bottom: 0.5rem;
}

.docs-breadcrumb-sep { opacity: 0.5; }
.docs-breadcrumb-current { color: rgb(var(--text-secondary)); }

.docs-article-title {
  font-size: 1.65rem;
  font-weight: 800;
  color: rgb(var(--text-primary));
  margin: 0 0 1.25rem;
  letter-spacing: -0.02em;
  line-height: 1.3;
}

.docs-article-body {
  font-size: 0.88rem;
  line-height: 1.78;
  color: rgb(var(--text-primary));
}

.docs-article-pre {
  font-family: inherit;
  white-space: pre-wrap;
  word-wrap: break-word;
  margin: 0;
  font-size: inherit;
  line-height: inherit;
  color: inherit;
  background: transparent;
  padding: 0;
}

.docs-article-footer {
  margin-top: 2.5rem;
  padding-top: 1.25rem;
  border-top: 1px dashed rgb(var(--border-subtle));
}

@media (max-width: 768px) {
  .docs-modal { max-width: 100%; height: 100%; border-radius: 0; }
  .docs-side { width: 180px; }
  .docs-content { padding: 1.25rem; }
  .docs-search { width: 160px; }
}
</style>
