<script setup lang="ts">
import { onMounted, ref, watch, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { NButton } from 'naive-ui'
import Sidebar from './Sidebar.vue'
import EditorPanel from './EditorPanel.vue'
import AiPanel from './AiPanel.vue'
import AdminDashboard from './AdminDashboard.vue'
import Resizer from './Resizer.vue'
import ProfileCenter from './ProfileCenter.vue'
import { useAppStore } from '../stores/app.js'
import { useAuthStore } from '../stores/auth.js'
import { useNotesStore } from '../stores/notes.js'

const notes = useNotesStore()
const auth = useAuthStore()
const app = useAppStore()
const { t } = useI18n()
const view = ref<'workspace' | 'admin'>('workspace')

// ==== 面板尺寸状态（持久化到 localStorage） ====
const sidebarWidth = ref(280)
const sidebarCollapsed = ref(false)
const aiWidth = ref(380)
const aiCollapsed = ref(false)

// 折叠后侧栏完全隐藏（width: 0），由 Resizer 浮出展开按钮接管交互
const sidebarCollapsedWidth = 0
const aiCollapsedWidth = 0

// ==== 专注模式：双侧栏全部隐藏，编辑器满屏 ====
const focusMode = ref(false)
function toggleFocus() {
  focusMode.value = !focusMode.value
}

const gridStyle = computed(() => {
  // 专注模式：双侧栏完全折叠
  const sw = focusMode.value || sidebarCollapsed.value ? sidebarCollapsedWidth : sidebarWidth.value
  const aw = focusMode.value || aiCollapsed.value ? aiCollapsedWidth : aiWidth.value
  return {
    gridTemplateColumns: `${sw}px minmax(0, 1fr) ${aw}px`
  }
})

const userInitials = computed(() => {
  const name = auth.user?.username || '?'
  return name.slice(0, 2).toUpperCase()
})

const rolePillClass = computed(() => {
  return auth.user?.role === 'admin' ? 'pill pill-success' : 'pill pill-info'
})

const statusPillClass = computed(() => {
  const s = (auth.user?.status || '').toLowerCase()
  if (s === 'active') return 'pill pill-success'
  if (s === 'disabled' || s === 'banned') return 'pill pill-warn'
  return 'pill pill-muted'
})

const statusLabel = computed(() => {
  const s = (auth.user?.status || '').toLowerCase()
  if (s === 'active') return '在线'
  if (s === 'disabled') return '已停用'
  if (s === 'banned') return '已封禁'
  return auth.user?.status || '未知'
})

// 个人中心模态
const profileOpen = ref(false)
const profileBtnRef = ref<HTMLElement | null>(null)
function openProfile() { profileOpen.value = true }
function closeProfile() { profileOpen.value = false }

onMounted(async () => {
  notes.fetchNotes()
  if (auth.token) {
    await auth.fetchMe().catch(() => {})
  }
})

watch(() => app.isDark, () => app.applyPreferences())
</script>

<template>
  <div class="app-aurora h-screen w-full flex flex-col bg-[rgb(var(--bg-app))] text-[rgb(var(--text-primary))] overflow-hidden">
    <!-- Top Bar -->
    <header class="app-topbar">
      <!-- Brand -->
      <div class="flex items-center gap-3 min-w-0 flex-1">
        <div class="brand-mark">N</div>
        <div class="min-w-0 leading-tight">
          <h1 class="text-[0.95rem] font-bold tracking-tight truncate">
            {{ app.systemInfo?.app_name || t('app.name') }}
          </h1>
          <div class="flex items-center gap-1.5 mt-0.5 flex-wrap">
            <span class="text-[0.68rem] text-[rgb(var(--text-muted))] font-mono">
              v{{ app.systemInfo?.app_version || '2.0.0' }}
            </span>
          </div>
        </div>
      </div>

      <!-- View Switcher (admin only) -->
      <div v-if="auth.isAdmin" class="seg mr-3">
        <button
          type="button"
          :class="view === 'workspace' ? 'is-active' : ''"
          @click="view = 'workspace'"
        >
          <span class="inline-flex items-center gap-1.5">
            <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 7h18M3 12h18M3 17h12" stroke-linecap="round"/></svg>
            {{ t('common.workspace') }}
          </span>
        </button>
        <button
          type="button"
          :class="view === 'admin' ? 'is-active' : ''"
          @click="view = 'admin'"
        >
          <span class="inline-flex items-center gap-1.5">
            <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2l3 7h7l-5.5 4.5L18 21l-6-4-6 4 1.5-7.5L2 9h7z" stroke-linecap="round" stroke-linejoin="round"/></svg>
            {{ t('common.admin') }}
          </span>
        </button>
      </div>

      <!-- Toolbar (侧边栏切换 + 个人中心) -->
      <div class="flex items-center gap-2">
        <!-- 视图控制按钮组（参考图2 风格：方形 + 圆角边框） -->
        <div class="topbar-btn-group" role="toolbar" aria-label="工作区视图控制">
          <button
            class="topbar-icon-btn"
            :class="{ 'is-on': !focusMode && !sidebarCollapsed }"
            :title="sidebarCollapsed ? '展开侧边栏' : '收起侧边栏'"
            :aria-label="sidebarCollapsed ? '展开侧边栏' : '收起侧边栏'"
            :aria-pressed="!sidebarCollapsed"
            @click="sidebarCollapsed = !sidebarCollapsed"
          >
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <rect x="3" y="4" width="18" height="16" rx="2"/>
              <line :x1="sidebarCollapsed ? 12 : 9" :y1="4" :x2="sidebarCollapsed ? 12 : 9" y2="20" />
              <path v-if="sidebarCollapsed" d="M14 9l3 3-3 3" />
            </svg>
          </button>
          <button
            class="topbar-icon-btn"
            :class="{ 'is-on': !focusMode && !aiCollapsed }"
            :title="aiCollapsed ? '展开 AI 面板' : '收起 AI 面板'"
            :aria-label="aiCollapsed ? '展开 AI 面板' : '收起 AI 面板'"
            :aria-pressed="!aiCollapsed"
            @click="aiCollapsed = !aiCollapsed"
          >
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <rect x="3" y="4" width="18" height="16" rx="2"/>
              <line :x1="aiCollapsed ? 12 : 15" :y1="4" :x2="aiCollapsed ? 12 : 15" y2="20" />
              <path v-if="aiCollapsed" d="M10 9l-3 3 3 3" />
            </svg>
          </button>
          <button
            class="topbar-icon-btn"
            :class="{ 'is-on': focusMode }"
            :title="focusMode ? '退出专注模式' : '专注模式'"
            :aria-label="focusMode ? '退出专注模式' : '专注模式'"
            :aria-pressed="focusMode"
            @click="toggleFocus"
          >
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M3 7V5a2 2 0 0 1 2-2h2"/>
              <path d="M17 3h2a2 2 0 0 1 2 2v2"/>
              <path d="M21 17v2a2 2 0 0 1-2 2h-2"/>
              <path d="M7 21H5a2 2 0 0 1-2-2v-2"/>
              <line x1="3" y1="12" x2="21" y2="12" stroke-dasharray="2 2"/>
            </svg>
          </button>
        </div>

        <div class="topbar-divider"></div>

        <button
          ref="profileBtnRef"
          class="profile-entry"
          :class="{ 'is-active': profileOpen }"
          title="个人中心"
          aria-label="个人中心"
          @click="openProfile"
        >
          <div class="w-7 h-7 rounded-full bg-gradient-to-br from-brand-500 to-violet-600 flex items-center justify-center text-white text-[0.68rem] font-bold shadow-soft flex-shrink-0">
            {{ userInitials }}
          </div>
          <span class="profile-entry-text">{{ auth.user?.username || '未登录' }}</span>
          <svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" class="opacity-60">
            <path d="M6 9l6 6 6-6" />
          </svg>
        </button>
      </div>
    </header>

    <!-- Body -->
    <AdminDashboard v-if="view === 'admin' && auth.isAdmin" class="flex-1 overflow-hidden animate-fade-in" />
    <div v-else class="workspace-grid animate-fade-in" :style="gridStyle">
      <div
        class="sidebar-pane h-full overflow-hidden border-r border-[rgb(var(--border-subtle))] relative"
        :class="{ 'is-collapsed': sidebarCollapsed }"
      >
        <Sidebar v-show="!sidebarCollapsed" />
        <Resizer
          side="right"
          v-model="sidebarWidth"
          v-model:collapsed="sidebarCollapsed"
          :min="220"
          :max="380"
          storage-key="sidebar"
        />
      </div>
      <div class="h-full overflow-hidden bg-[rgb(var(--bg-app))] flex-1 min-w-0">
        <EditorPanel />
      </div>
      <div
        class="ai-pane h-full overflow-hidden border-l border-[rgb(var(--border-subtle))] relative"
        :class="{ 'is-collapsed': aiCollapsed }"
      >
        <Resizer
          side="left"
          v-model="aiWidth"
          v-model:collapsed="aiCollapsed"
          :min="300"
          :max="560"
          storage-key="ai-panel"
        />
        <AiPanel v-show="!aiCollapsed" />
      </div>
    </div>

    <!-- 个人中心模态（独立 z-index，置于最顶层） -->
    <ProfileCenter :open="profileOpen" @update:open="profileOpen = $event" />
  </div>
</template>
