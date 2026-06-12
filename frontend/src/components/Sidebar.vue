<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useMessage, NButton, NSpin, NEmpty, NInput, NPopconfirm } from 'naive-ui'
import { useI18n } from 'vue-i18n'
import { request } from '../api/http'
import { useAuthStore } from '../stores/auth'
import { useNotesStore } from '../stores/notes'
import DocumentUploader from './DocumentUploader.vue'

const auth = useAuthStore()
const notes = useNotesStore()
const message = useMessage()
const { t } = useI18n()
const search = ref('')
type Filter = 'all' | 'recent'
const filter = ref<Filter>('all')

const filteredNotes = computed(() => {
  const q = search.value.trim().toLowerCase()
  let list = notes.notes
  if (filter.value === 'recent') {
    list = [...list].sort((a: any, b: any) => (b.updated_at || '').localeCompare(a.updated_at || ''))
  }
  if (!q) return list
  return list.filter((n: any) =>
    (n.title || '').toLowerCase().includes(q) || (n.content || '').toLowerCase().includes(q)
  )
})

const counts = computed(() => ({
  all: notes.notes.length,
  recent: Math.min(notes.notes.length, 5)
}))

async function createNote() {
  try {
    await notes.createNote()
    message.success('已创建笔记')
  } catch (error: any) {
    message.error(error.message || '创建失败')
  }
}

async function deleteNote(id: number) {
  // 二次确认由 NPopconfirm 内置按钮提供；此处仅在用户点击"确认删除"后执行
  try {
    await notes.deleteNote(id)
    message.success('已删除')
  } catch (error: any) {
    message.error(error.message || '删除失败')
  }
}

onMounted(() => {
  // 刷新用量以保持状态同步（个人中心 / 概览读取）
  request<any>('/api/notes/usage/summary').catch(() => null)
})
</script>

<template>
  <aside class="sidebar h-full flex flex-col bg-[rgb(var(--bg-surface))]">
    <!-- Brand header (新建笔记) -->
    <div class="sidebar-brand">
      <NButton
        type="primary"
        block
        class="new-note-btn"
        @click="createNote"
      >
        <span class="inline-flex items-center gap-1.5">
          <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>
          <span>{{ t('notes.new') }}</span>
          <kbd class="kbd-hint">⌘N</kbd>
        </span>
      </NButton>
    </div>

    <!-- Search & Filter -->
    <div class="sidebar-search-block">
      <NInput
        v-model:value="search"
        size="small"
        placeholder="搜索笔记…"
        clearable
        class="sidebar-search"
      >
        <template #prefix>
          <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="text-[rgb(var(--text-muted))]">
            <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
          </svg>
        </template>
      </NInput>
      <div class="filter-row">
        <button
          v-for="f in (['all', 'recent'] as const)"
          :key="f"
          class="filter-chip"
          :class="{ 'is-active': filter === f }"
          @click="filter = f"
        >
          {{ f === 'all' ? '全部' : '最近' }}
          <span class="filter-count">{{ counts[f] }}</span>
        </button>
      </div>
    </div>

    <!-- Notes List -->
    <div class="sidebar-list-wrap">
      <div class="sidebar-list-head">
        <span class="head-label">
          <span class="head-bullet"></span>
          {{ filter === 'all' ? 'All Notes' : 'Recent' }}
        </span>
        <span class="head-count">{{ filteredNotes.length }}</span>
      </div>

      <NSpin :show="notes.loading" class="sidebar-spin">
        <NEmpty v-if="!filteredNotes.length" :description="search ? '无匹配笔记' : t('notes.empty')" class="py-8" />
        <div v-else class="note-stack">
          <div
            v-for="note in filteredNotes"
            :key="note.id"
            class="note-card group"
            :class="note.id === notes.activeNoteId ? 'is-active' : ''"
            @click="notes.activeNoteId = note.id"
          >
            <span class="note-bullet" aria-hidden="true"></span>
            <div class="note-body">
              <p class="note-title">
                {{ note.title || '未命名笔记' }}
              </p>
              <p class="note-meta">
                <svg viewBox="0 0 24 24" width="9" height="9" fill="none" stroke="currentColor" stroke-width="2" class="inline-block -mt-0.5">
                  <circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2" stroke-linecap="round"/>
                </svg>
                <span>{{ note.updated_at }}</span>
              </p>
            </div>
            <NPopconfirm
              @positive-click="deleteNote(note.id)"
              placement="left"
              :show-icon="false"
              trigger="click"
              positive-text="确认删除"
              negative-text="取消"
              :positive-button-props="{ type: 'error', size: 'small' }"
              :negative-button-props="{ size: 'small' }"
            >
              <template #trigger>
                <button
                  class="note-delete"
                  title="删除"
                  aria-label="删除笔记"
                >
                  <svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M3 6h18M8 6V4a2 2 0 012-2h4a2 2 0 012 2v2M19 6l-1 14a2 2 0 01-2 2H8a2 2 0 01-2-2L5 6" stroke-linecap="round" stroke-linejoin="round"/>
                  </svg>
                </button>
              </template>
              <div class="confirm-title">
                <span class="confirm-icon" aria-hidden="true">
                  <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/>
                    <line x1="12" y1="9" x2="12" y2="13"/>
                    <line x1="12" y1="17" x2="12.01" y2="17"/>
                  </svg>
                </span>
                <span>删除笔记</span>
              </div>
              <div class="confirm-body">
                确认删除笔记
                <strong class="confirm-name">「{{ note.title || '未命名笔记' }}」</strong>
                ？<br/>该操作<span class="confirm-danger">不可撤销</span>。
              </div>
            </NPopconfirm>
          </div>
        </div>
      </NSpin>
    </div>

    <!-- Document Uploader -->
    <DocumentUploader @uploaded="refreshUsage" />
  </aside>
</template>

<style scoped>
/* ============================================================
   Brand area — new note button (compact, glassy)
   ============================================================ */
.kbd-hint {
  display: inline-flex;
  align-items: center;
  margin-left: 0.35rem;
  padding: 0 4px;
  height: 15px;
  font-size: 0.58rem;
  font-family: 'SF Mono', 'JetBrains Mono', monospace;
  font-weight: 600;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.22);
  color: rgba(255, 255, 255, 0.95);
  border: 1px solid rgba(255, 255, 255, 0.32);
  border-bottom-width: 1.5px;
  line-height: 1;
}

.new-note-btn {
  height: 34px !important;
  border-radius: 9px !important;
  font-size: 0.78rem !important;
  font-weight: 600 !important;
  letter-spacing: 0.01em;
  box-shadow: 0 4px 14px -4px rgb(var(--brand-500) / 0.45) !important;
  transition: all 0.2s var(--ease-out) !important;
}

.new-note-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 6px 18px -4px rgb(var(--brand-500) / 0.6) !important;
}

.new-note-btn:active {
  transform: translateY(0);
}

.sidebar-brand {
  padding: 0.6rem 0.7rem 0.55rem;
  border-bottom: 1px solid rgb(var(--border-subtle));
}

/* ============================================================
   Search & filter
   ============================================================ */
.sidebar-search-block {
  padding: 0.55rem 0.7rem 0.5rem;
  border-bottom: 1px solid rgb(var(--border-subtle));
  flex-shrink: 0;
}

.sidebar-search :deep(.n-input) {
  border-radius: 8px;
  transition: box-shadow 0.18s var(--ease-out);
}

.sidebar-search :deep(.n-input:focus-within) {
  box-shadow: 0 0 0 3px rgb(var(--brand-500) / 0.12);
}

.filter-row {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  margin-top: 0.45rem;
}

.filter-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0.15rem 0.5rem;
  font-size: 0.68rem;
  font-weight: 500;
  border-radius: 999px;
  background: transparent;
  border: 1px solid transparent;
  color: rgb(var(--text-secondary));
  cursor: pointer;
  transition: all 0.18s var(--ease-out);
}

.filter-chip:hover {
  background: rgb(var(--bg-muted));
  color: rgb(var(--text-primary));
}

.filter-chip.is-active {
  background: rgb(var(--brand-500) / 0.12);
  color: rgb(var(--brand-700));
  border-color: rgb(var(--brand-500) / 0.25);
}

:global(.dark) .filter-chip.is-active {
  color: rgb(var(--brand-300));
  background: rgb(var(--brand-500) / 0.18);
}

.filter-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 16px;
  height: 14px;
  padding: 0 4px;
  font-size: 0.55rem;
  font-weight: 600;
  font-family: 'SF Mono', monospace;
  border-radius: 999px;
  background: rgb(var(--bg-elevated));
  color: rgb(var(--text-muted));
}

.filter-chip.is-active .filter-count {
  background: rgb(var(--brand-500));
  color: white;
}

/* ============================================================
   Notes list
   ============================================================ */
.sidebar-list-wrap {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.sidebar-spin { display: flex; flex-direction: column; flex: 1; min-height: 0; }

.sidebar-list-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.6rem 0.85rem 0.35rem;
  flex-shrink: 0;
}

.head-label {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.6rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: rgb(var(--text-secondary));
}

.head-bullet {
  width: 4px;
  height: 4px;
  border-radius: 999px;
  background: rgb(var(--brand-500));
  box-shadow: 0 0 0 2px rgb(var(--brand-500) / 0.18);
}

.head-count {
  font-size: 0.62rem;
  font-weight: 600;
  font-family: 'SF Mono', monospace;
  padding: 1px 6px;
  border-radius: 999px;
  background: rgb(var(--bg-muted));
  color: rgb(var(--text-muted));
  border: 1px solid rgb(var(--border-subtle));
}

.note-stack {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 0 0.4rem 0.75rem;
  overflow-y: auto;
  flex: 1;
  min-height: 0;
  scrollbar-gutter: stable;
}

.note-card {
  position: relative;
  display: flex;
  align-items: flex-start;
  gap: 0.55rem;
  padding: 0.5rem 0.55rem 0.55rem;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.18s var(--ease-out);
  border: 1px solid transparent;
  background: transparent;
}

.note-card:hover {
  background: rgb(var(--bg-muted));
  transform: translateX(2px);
}

.note-card.is-active {
  background: linear-gradient(135deg, rgb(var(--brand-500) / 0.12), rgb(var(--brand-500) / 0.04));
  border-color: rgb(var(--brand-500) / 0.32);
  transform: translateX(2px);
}

:global(.dark) .note-card.is-active {
  background: linear-gradient(135deg, rgb(var(--brand-500) / 0.18), rgb(var(--brand-500) / 0.06));
  border-color: rgb(var(--brand-500) / 0.42);
}

.note-bullet {
  width: 5px;
  height: 5px;
  border-radius: 999px;
  background: rgb(var(--border-default));
  margin-top: 0.4rem;
  flex-shrink: 0;
  transition: all 0.2s var(--ease-out);
}

.note-card:hover .note-bullet {
  background: rgb(var(--brand-400));
  transform: scale(1.3);
}

.note-card.is-active .note-bullet {
  background: rgb(var(--brand-500));
  box-shadow: 0 0 0 3px rgb(var(--brand-500) / 0.2);
}

.note-body {
  flex: 1;
  min-width: 0;
}

.note-title {
  font-size: 0.78rem;
  font-weight: 500;
  color: rgb(var(--text-primary));
  line-height: 1.35;
  letter-spacing: -0.005em;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.note-card.is-active .note-title {
  color: rgb(var(--brand-700));
  font-weight: 600;
}

:global(.dark) .note-card.is-active .note-title {
  color: rgb(var(--brand-300));
}

.note-meta {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  font-size: 0.62rem;
  color: rgb(var(--text-muted));
  margin-top: 0.15rem;
  line-height: 1.2;
  font-variant-numeric: tabular-nums;
}

.note-delete {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 5px;
  background: transparent;
  border: 0;
  color: rgb(var(--text-muted));
  cursor: pointer;
  flex-shrink: 0;
  opacity: 0;
  transition: all 0.15s var(--ease-out);
  margin-top: 0.1rem;
}

.note-card:hover .note-delete { opacity: 0.7; }
.note-card .note-delete:hover { opacity: 1; background: rgb(239 68 68 / 0.1); color: rgb(239 68 68); }

/* ============================================================
   Custom thin scrollbar for note list
   ============================================================ */
.note-stack::-webkit-scrollbar { width: 6px; }
.note-stack::-webkit-scrollbar-track { background: transparent; }
.note-stack::-webkit-scrollbar-thumb {
  background: rgb(var(--border-subtle));
  border-radius: 999px;
}
.note-stack::-webkit-scrollbar-thumb:hover { background: rgb(var(--border-default)); }

/* ============================================================
   Delete confirmation popover
   ============================================================ */
.confirm-title {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.85rem;
  font-weight: 600;
  color: rgb(var(--text-primary));
  padding-bottom: 0.3rem;
}

.confirm-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 6px;
  background: rgb(239 68 68 / 0.12);
  color: rgb(239 68 68);
  flex-shrink: 0;
}

:global(.dark) .confirm-icon {
  background: rgb(239 68 68 / 0.18);
  color: rgb(248 113 113);
}

.confirm-body {
  font-size: 0.78rem;
  line-height: 1.55;
  color: rgb(var(--text-secondary));
  margin: 0.1rem 0 0.3rem;
}

.confirm-name {
  color: rgb(var(--text-primary));
  font-weight: 600;
  padding: 0 2px;
  background: rgb(var(--bg-muted));
  border-radius: 4px;
  margin: 0 1px;
}

.confirm-danger {
  color: rgb(239 68 68);
  font-weight: 600;
  margin: 0 1px;
}

:global(.dark) .confirm-danger { color: rgb(248 113 113); }
</style>
