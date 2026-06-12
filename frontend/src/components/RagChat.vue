<script setup lang="ts">
import { ref } from 'vue'
import { useMessage, NButton, NSelect, NInputNumber, NInput } from 'naive-ui'
import { useI18n } from 'vue-i18n'
import { streamPost } from '../api/sse'
import type { StreamMeta } from '../api/types'

const message = useMessage()
const { t } = useI18n()
const question = ref('')
const answer = ref('')
const loading = ref(false)
const model = ref<'auto' | 'qwen' | 'deepseek'>('auto')
const topK = ref(5)
const meta = ref<StreamMeta>({})

// 检索来源区整体折叠（默认折叠：只显示头部和首条标题；点击展开所有来源）
const sourcesExpanded = ref(false)
// 每条来源独立折叠（true = 折叠只显示标题/分数；false = 展开显示 preview）
const sourceItemExpanded = ref<Record<number, boolean>>({})

function toggleSources() { sourcesExpanded.value = !sourcesExpanded.value }
function toggleSource(i: number) {
  sourceItemExpanded.value[i] = !sourceItemExpanded.value[i]
}

async function ask() {
  if (!question.value.trim()) return
  answer.value = ''
  meta.value = {}
  loading.value = true
  await streamPost(
    '/api/chat/rag/stream',
    { question: question.value, model: model.value, top_k: topK.value },
    {
      onMeta: (data) => (meta.value = data),
      onToken: (token) => (answer.value += token),
      onDone: () => {
        loading.value = false
        // 完成后默认折叠来源列表，避免长内容喧宾夺主
        sourcesExpanded.value = false
        // 重置单项展开状态
        sourceItemExpanded.value = {}
      },
      onError: (msg) => {
        loading.value = false
        message.error(msg)
      }
    },
    1
  )
}

function onKeydown(e: KeyboardEvent) {
  if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
    e.preventDefault()
    ask()
  }
}
</script>

<template>
  <div class="rag-shell">
    <!-- 上方：流式输出与来源（可滚动） -->
    <div class="rag-stream">
      <div
        v-if="meta.provider"
        class="meta-bar"
      >
        <span class="pill pill-info meta-pill">Model · {{ meta.provider }}</span>
        <span class="meta-reason">{{ meta.reason }}</span>
        <span v-if="meta.algorithm" class="pill pill-success meta-pill">RAG · {{ meta.algorithm }}</span>
      </div>

      <div
        class="ai-bubble"
        :class="{ 'is-streaming': loading }"
      >
        <div v-if="!answer && !loading" class="idle-hint">
          <span class="typing-dots">
            <span></span><span></span><span></span>
          </span>
          <span>等待提问…</span>
        </div>
        <div class="ai-output">{{ answer }}</div>
      </div>

      <div
        v-if="meta.sources?.length"
        class="sources"
        :class="{ 'is-expanded': sourcesExpanded }"
      >
        <button
          class="sources-head"
          type="button"
          :aria-expanded="sourcesExpanded"
          @click="toggleSources"
        >
          <span class="brand-mark sm">S</span>
          <p class="sources-title">{{ t('ai.source') }}</p>
          <span class="sources-count">{{ meta.sources.length }}</span>
          <svg
            class="sources-chevron"
            viewBox="0 0 24 24"
            width="13"
            height="13"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <polyline points="6 9 12 15 18 9" />
          </svg>
        </button>

        <!-- 折叠态：仅显示关键摘要（来源数 + Top-1 标题） -->
        <div v-if="!sourcesExpanded" class="sources-summary" @click="toggleSources">
          <span class="summary-label">Top-1</span>
          <span class="summary-name">{{ meta.sources[0]?.title }}</span>
          <span class="pill pill-info source-score">score {{ meta.sources[0]?.score }}</span>
        </div>

        <!-- 展开态：每条来源为独立卡片，可单独折叠/展开 -->
        <transition-group
          v-else
          tag="div"
          name="src-fade"
          class="sources-list"
        >
          <div
            v-for="(source, index) in meta.sources"
            :key="index"
            class="source-item"
            :class="{ 'is-open': !sourceItemExpanded[index] }"
          >
            <button
              class="source-row"
              type="button"
              :aria-expanded="!sourceItemExpanded[index]"
              @click="toggleSource(index)"
            >
              <span class="source-name">{{ source.title }}</span>
              <span class="pill pill-info source-score">score {{ source.score }}</span>
              <svg
                class="source-chevron"
                viewBox="0 0 24 24"
                width="11"
                height="11"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <polyline points="6 9 12 15 18 9" />
              </svg>
            </button>

            <div
              class="source-detail"
              :class="{ 'is-collapsed': sourceItemExpanded[index] }"
            >
              <div class="source-scores">
                vector {{ source.vector_score }} · lexical {{ source.lexical_score }}
              </div>
              <div class="source-preview">{{ source.preview }}</div>
            </div>
          </div>
        </transition-group>
      </div>
    </div>

    <!-- 底部：固定控制区（模型 / Top-K / 输入 / 发送） -->
    <div class="rag-controls">
      <div class="ctrl-row">
        <div class="ctrl-stack">
          <span class="ctrl-label">模型</span>
          <NSelect
            v-model:value="model"
            size="small"
            :options="[
              { label: t('ai.modelAuto'), value: 'auto' },
              { label: 'Qwen', value: 'qwen' },
              { label: 'DeepSeek', value: 'deepseek' }
            ]"
            class="ctrl-model"
          />
        </div>
        <div class="ctrl-stack">
          <span class="ctrl-label">Top-K</span>
          <NInputNumber
            v-model:value="topK"
            :min="1"
            :max="12"
            size="small"
            button-placement="both"
            class="ctrl-topk"
          />
        </div>
      </div>

      <NInput
        v-model:value="question"
        type="textarea"
        :autosize="{ minRows: 2, maxRows: 5 }"
        placeholder="基于你的私有笔记和上传文档提问…  (⌘/Ctrl + Enter 发送)"
        size="small"
        class="ctrl-input"
        @keydown="onKeydown"
      />

      <NButton
        type="primary"
        :loading="loading"
        size="small"
        class="ctrl-submit"
        @click="ask"
      >
        <span class="inline-flex items-center gap-1.5">
          <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/>
          </svg>
          {{ t('ai.ask') }}
        </span>
      </NButton>
    </div>
  </div>
</template>

<style scoped>
.rag-shell {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

/* ========== 上方：流式输出与来源 ========== */
.rag-stream {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 0.75rem 0.8rem;
  display: flex;
  flex-direction: column;
  gap: 0.7rem;
}

.rag-stream::-webkit-scrollbar { width: 6px; }
.rag-stream::-webkit-scrollbar-track { background: transparent; }
.rag-stream::-webkit-scrollbar-thumb {
  background: rgb(var(--border-subtle));
  border-radius: 999px;
}

.meta-bar {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.4rem 0.55rem;
  background: rgb(var(--bg-muted));
  border: 1px solid rgb(var(--border-subtle));
  border-radius: 8px;
  font-size: 0.7rem;
  font-family: 'SF Mono', 'JetBrains Mono', monospace;
  flex-wrap: wrap;
}

.meta-pill { font-size: 0.6rem !important; }
.meta-reason {
  color: rgb(var(--text-muted));
  font-size: 0.66rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  min-width: 0;
}

.ai-bubble {
  flex: 1;
  min-height: 100px;
  padding: 0.6rem 0.7rem;
  background: rgb(var(--bg-surface));
  border: 1px solid rgb(var(--border-subtle));
  border-radius: 10px;
  font-size: 0.82rem;
  line-height: 1.7;
  color: rgb(var(--text-primary));
  overflow-wrap: break-word;
  position: relative;
}

.ai-bubble.is-streaming::after {
  content: '▍';
  display: inline-block;
  margin-left: 1px;
  color: rgb(var(--brand-500));
  animation: blink 1s steps(2) infinite;
}

@keyframes blink { 50% { opacity: 0; } }

.idle-hint {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: rgb(var(--text-muted));
  font-size: 0.78rem;
}

.ai-output:empty { display: none; }

.sources {
  border: 1px solid rgb(var(--border-subtle));
  border-radius: 10px;
  padding: 0.55rem 0.7rem 0.6rem;
  background-color: rgb(var(--bg-surface));
  /* 关键：卡片容器不限制高度，由内容自然撑开 */
  height: auto;
  align-self: stretch;
  min-width: 0;
  /* 关键修复：sources 容器创建独立层叠上下文，避免内部 source-item 视觉重叠 */
  position: relative;
  isolation: isolate;
}

/* 头部按钮（可点击） */
.sources-head {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  width: 100%;
  background: transparent;
  border: 0;
  padding: 0.1rem 0;
  cursor: pointer;
  color: inherit;
  text-align: left;
  font: inherit;
}

.sources-head:hover .sources-chevron { color: rgb(var(--brand-500)); }
.sources-head:focus-visible {
  outline: 2px solid rgb(var(--brand-500) / 0.5);
  outline-offset: 4px;
  border-radius: 6px;
}

.sources-head .brand-mark.sm {
  width: 22px;
  height: 22px;
  border-radius: 6px;
  font-size: 0.6rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  background: linear-gradient(135deg, rgb(var(--brand-500)), rgb(var(--brand-700)));
  color: white;
  box-shadow: 0 2px 6px -1px rgb(var(--brand-500) / 0.4);
  flex-shrink: 0;
}

.sources-title {
  font-size: 0.78rem;
  font-weight: 600;
  color: rgb(var(--text-primary));
}

.sources-count {
  margin-left: auto;
  font-size: 0.65rem;
  font-family: 'SF Mono', monospace;
  padding: 1px 6px;
  border-radius: 999px;
  background: rgb(var(--bg-muted));
  color: rgb(var(--text-muted));
  border: 1px solid rgb(var(--border-subtle));
  margin-right: 0.35rem;
}

.sources-chevron {
  color: rgb(var(--text-muted));
  transition: transform 0.25s var(--ease-out), color 0.2s var(--ease-out);
  flex-shrink: 0;
}

.sources.is-expanded .sources-chevron { transform: rotate(180deg); }

/* 折叠态摘要条（点击可展开） */
.sources-summary {
  margin-top: 0.4rem;
  padding: 0.42rem 0.55rem;
  border: 1px dashed rgb(var(--border-subtle));
  border-radius: 8px;
  background: rgb(var(--bg-muted) / 0.45);
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
  transition: background 0.18s var(--ease-out), border-color 0.18s var(--ease-out);
  min-width: 0;
}

.sources-summary:hover {
  background: rgb(var(--bg-muted));
  border-color: rgb(var(--brand-500) / 0.35);
}

.summary-label {
  font-size: 0.58rem;
  font-family: 'SF Mono', monospace;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: rgb(var(--text-muted));
  font-weight: 700;
  flex-shrink: 0;
}

.summary-name {
  font-size: 0.72rem;
  color: rgb(var(--text-primary));
  font-weight: 500;
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 展开态来源列表 */
.sources-list {
  display: flex;
  flex-direction: column;
  margin-top: 0.45rem;
}

/* 卡片自适应内容：高度跟随内容自然展开 */
.source-item {
  padding: 0.55rem 0.55rem 0.6rem;
  /* 关键：让 source-item 自带一层不透明背景 + 边框 + 阴影，展开后不与下方卡片文字"穿透" */
  background-color: rgb(var(--bg-elevated));
  border: 1px solid rgb(var(--border-subtle));
  border-radius: 8px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06), 0 1px 3px rgba(0, 0, 0, 0.04);
  margin-top: 0.5rem;
  min-width: 0;
  max-width: 100%;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  /* 关键修复：使用 min-content 包裹长内容 */
  height: auto;
  overflow: hidden;
  /* 关键修复：创建独立层叠上下文，防止子元素(grid/flex 内容)穿透到下方卡片 */
  position: relative;
  z-index: 1;
  isolation: isolate;
  transition: background-color 0.2s var(--ease-out), border-color 0.2s var(--ease-out);
}

.source-item:hover { background: rgb(var(--bg-elevated) / 1); }

.source-item:first-child { margin-top: 0; }

/* 卡片头部（可点击） */
.source-row {
  display: flex;
  align-items: center;
  justify-content: flex-start;
  gap: 0.5rem;
  background: transparent;
  border: 0;
  padding: 0;
  cursor: pointer;
  color: inherit;
  font: inherit;
  text-align: left;
  width: 100%;
  min-width: 0;
}

.source-row:hover .source-chevron { color: rgb(var(--brand-500)); }
.source-row:focus-visible {
  outline: 2px solid rgb(var(--brand-500) / 0.5);
  outline-offset: 3px;
  border-radius: 4px;
}

.source-name {
  font-size: 0.74rem;
  font-weight: 600;
  color: rgb(var(--text-primary));
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  min-width: 0;
}

.source-score { font-size: 0.6rem !important; flex-shrink: 0; }

.source-chevron {
  color: rgb(var(--text-muted));
  transition: transform 0.25s var(--ease-out), color 0.2s var(--ease-out);
  flex-shrink: 0;
}

.source-item.is-open .source-chevron { transform: rotate(180deg); }

/* 详情容器：通过 max-height 模拟折叠（关键修复：不用 line-clamp，自然展开） */
.source-detail {
  display: grid;
  grid-template-rows: 1fr;
  transition: grid-template-rows 0.3s var(--ease-out),
              opacity 0.25s var(--ease-out),
              margin-top 0.25s var(--ease-out);
  opacity: 1;
  min-width: 0;
  max-width: 100%;
}

.source-detail.is-collapsed {
  grid-template-rows: 0fr;
  opacity: 0;
  margin-top: 0;
}

.source-detail > * { min-width: 0; min-height: 0; }

.source-detail.is-collapsed > * { visibility: hidden; }

.source-scores {
  font-size: 0.62rem;
  color: rgb(var(--text-muted));
  font-family: 'SF Mono', monospace;
  overflow-wrap: anywhere;
  word-break: break-word;
}

.source-preview {
  font-size: 0.72rem;
  color: rgb(var(--text-secondary));
  margin-top: 0.3rem;
  line-height: 1.55;
  /* 关键修复：长文本/长 URL 强制换行，避免溢出卡片 */
  word-break: break-word;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
  min-width: 0;
  max-width: 100%;
}

/* 展开/收起过渡 */
.src-fade-enter-active,
.src-fade-leave-active { transition: opacity 0.2s var(--ease-out), transform 0.2s var(--ease-out); }
.src-fade-enter-from { opacity: 0; transform: translateY(-4px); }
.src-fade-leave-to { opacity: 0; transform: translateY(-4px); }

/* ========== 下方：固定控制区 ========== */
.rag-controls {
  flex-shrink: 0;
  padding: 0.7rem 0.85rem 0.8rem;
  border-top: 1px solid rgb(var(--border-subtle));
  background: linear-gradient(180deg, transparent, rgb(var(--bg-muted) / 0.4));
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.ctrl-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.5rem;
}

.ctrl-stack {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  min-width: 0;
}

.ctrl-label {
  font-size: 0.58rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: rgb(var(--text-muted));
  font-family: 'SF Mono', 'JetBrains Mono', monospace;
  line-height: 1;
  padding-left: 0.15rem;
  user-select: none;
}

.ctrl-model,
.ctrl-topk { width: 100%; display: block; }

.ctrl-model :deep(.n-base-selection) {
  width: 100%;
  border-radius: 6px;
}

.ctrl-topk :deep(.n-input-number) {
  width: 100%;
  border-radius: 6px;
}
.ctrl-topk :deep(.n-input-number .n-input) { background: transparent; }

.ctrl-input :deep(.n-input) {
  border-radius: 9px;
  transition: box-shadow 0.18s var(--ease-out);
}
.ctrl-input :deep(.n-input:focus-within) {
  box-shadow: 0 0 0 3px rgb(var(--brand-500) / 0.12);
}

.ctrl-submit {
  height: 32px !important;
  border-radius: 9px !important;
  font-size: 0.8rem !important;
  font-weight: 600 !important;
  letter-spacing: 0.01em;
  box-shadow: 0 4px 14px -4px rgb(var(--brand-500) / 0.45) !important;
  transition: all 0.2s var(--ease-out) !important;
}

.ctrl-submit:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 6px 18px -4px rgb(var(--brand-500) / 0.6) !important;
}

.ctrl-submit:active:not(:disabled) { transform: translateY(0); }
</style>
