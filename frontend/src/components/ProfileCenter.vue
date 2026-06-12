<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { NProgress, NEmpty, NSelect, NButton, NSwitch, NTag, NTooltip } from 'naive-ui'
import { useAppStore } from '../stores/app.js'
import { useAuthStore } from '../stores/auth.js'
import { request } from '../api/http'
import { formatBytes, percent } from '../utils/format'
import HelpDocs from './HelpDocs.vue'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ (e: 'update:open', v: boolean): void }>()

const { t } = useI18n()
const app = useAppStore()
const auth = useAuthStore()

// ========== 内部导航 ==========
type Section = 'overview' | 'quota' | 'settings' | 'docs'
const section = ref<Section>('overview')

watch(() => props.open, (v) => {
  if (v) refreshUsage()
})

function close() {
  emit('update:open', false)
}

// ========== 退出登录确认 ==========
const showLogoutConfirm = ref(false)
function confirmLogout() {
  auth.logout()
  showLogoutConfirm.value = false
  close()
}

// ========== 存储配额（迁移自 Sidebar） ==========
const usagePayload = ref<any>(null)
const usageLoading = ref(false)

async function refreshUsage() {
  if (!auth.user) return
  usageLoading.value = true
  try {
    usagePayload.value = await request<any>('/api/notes/usage/summary').catch(() => null)
  } finally {
    usageLoading.value = false
  }
}

const storagePercent = computed(() => {
  const usage = usagePayload.value?.usage?.storage_bytes || 0
  const quota = (usagePayload.value?.quota?.storage_quota_mb || auth.user?.storage_quota_mb || 1) * 1024 * 1024
  return percent(usage, quota)
})

const storageLabel = computed(() => {
  const usage = usagePayload.value?.usage?.storage_bytes || 0
  const quota = (usagePayload.value?.quota?.storage_quota_mb || auth.user?.storage_quota_mb || 1) * 1024 * 1024
  return `${formatBytes(usage)} / ${formatBytes(quota)}`
})

const progressColor = computed(() => {
  if (storagePercent.value > 80) return '#ef4444'
  if (storagePercent.value > 60) return '#f59e0b'
  return undefined
})

const usageStats = computed(() => ({
  notes: usagePayload.value?.usage?.note_count || 0,
  docs: usagePayload.value?.usage?.document_count || 0,
  used: formatBytes(usagePayload.value?.usage?.storage_bytes || 0),
  quotaMb: auth.user?.storage_quota_mb || 0
}))

// ========== 偏好（迁移自顶栏） ==========
async function switchLang(value: string) {
  app.setLanguage(value as 'zh-CN' | 'en-US')
  await auth.updatePreferences({ preferred_language: value }).catch(() => undefined)
}

async function switchTheme(value: string) {
  app.setTheme(value as 'light' | 'dark' | 'system')
  await auth.updatePreferences({ theme: value }).catch(() => undefined)
}

// ========== 用户信息 ==========
const userInitials = computed(() => {
  const name = auth.user?.username || '?'
  return name.slice(0, 2).toUpperCase()
})

const roleLabel = computed(() => {
  const r = (auth.user?.role || '').toLowerCase()
  return r === 'admin' ? '管理员' : r === 'user' ? '普通用户' : auth.user?.role || '用户'
})

const statusLabel = computed(() => {
  const s = (auth.user?.status || '').toLowerCase()
  if (s === 'active') return '在线'
  if (s === 'disabled') return '已停用'
  if (s === 'banned') return '已封禁'
  return auth.user?.status || '未知'
})

// ========== 帮助文档入口 ==========
const showDocs = ref(false)

// 键盘 ESC 关闭
function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    if (showDocs.value) showDocs.value = false
    else close()
  }
}

onMounted(() => {
  if (props.open) refreshUsage()
  window.addEventListener('keydown', onKey)
})

// 关闭时清理文档子页
watch(() => props.open, (v) => {
  if (!v) showDocs.value = false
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
    <div v-if="open" class="pc-overlay" @click.self="close">
      <transition
        enter-active-class="transition duration-300 ease-out"
        enter-from-class="opacity-0 scale-95 -translate-y-2"
        enter-to-class="opacity-100 scale-100 translate-y-0"
        leave-active-class="transition duration-200 ease-in"
        leave-from-class="opacity-100 scale-100"
        leave-to-class="opacity-0 scale-95"
      >
        <div v-if="open" class="pc-modal" role="dialog" aria-modal="true" aria-label="个人中心">
          <!-- Header -->
          <header class="pc-header">
            <div class="flex items-center gap-3 min-w-0 flex-1">
              <div class="w-12 h-12 rounded-2xl bg-gradient-to-br from-brand-500 to-violet-600 flex items-center justify-center text-white text-[1.05rem] font-bold shadow-glow flex-shrink-0">
                {{ userInitials }}
              </div>
              <div class="min-w-0 flex-1">
                <div class="flex items-center gap-2 flex-wrap">
                  <h2 class="text-[1.05rem] font-bold text-[rgb(var(--text-primary))] truncate">
                    {{ auth.user?.username || '访客' }}
                  </h2>
                  <span class="pill pill-info">
                    <span class="dot"></span>
                    {{ roleLabel }}
                  </span>
                </div>
                <p class="text-[0.75rem] text-[rgb(var(--text-muted))] truncate mt-0.5">
                  {{ auth.user?.email || '未设置邮箱' }}
                </p>
              </div>
            </div>
            <button class="pc-icon-btn" title="关闭 (Esc)" @click="close">
              <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
                <path d="M18 6L6 18M6 6l12 12" />
              </svg>
            </button>
          </header>

          <!-- Body -->
          <div class="pc-body">
            <!-- Sidebar nav -->
            <nav class="pc-nav">
              <button class="pc-nav-item" :class="{ 'is-active': section === 'overview' }" @click="section = 'overview'">
                <span class="pc-nav-icon">
                  <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
                </span>
                <span>概览</span>
              </button>
              <button class="pc-nav-item" :class="{ 'is-active': section === 'quota' }" @click="section = 'quota'">
                <span class="pc-nav-icon">
                  <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><path d="M3.27 6.96L12 12.01l8.73-5.05M12 22.08V12"/></svg>
                </span>
                <span>空间配额</span>
              </button>
              <button class="pc-nav-item" :class="{ 'is-active': section === 'settings' }" @click="section = 'settings'">
                <span class="pc-nav-icon">
                  <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h0a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v0a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
                </span>
                <span>偏好设置</span>
              </button>
              <button class="pc-nav-item" :class="{ 'is-active': section === 'docs' }" @click="showDocs = true">
                <span class="pc-nav-icon">
                  <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>
                </span>
                <span>帮助文档</span>
                <span class="pc-nav-hint">↗</span>
              </button>

              <div class="pc-nav-divider"></div>

              <div class="px-3 py-1.5 text-[0.6rem] font-bold uppercase tracking-widest text-[rgb(var(--text-muted))]">
                账户
              </div>
              <div class="px-3 py-2 text-[0.72rem] text-[rgb(var(--text-secondary))]">
                <div class="flex items-center justify-between">
                  <span>状态</span>
                  <span class="pill pill-success !text-[0.6rem]">
                    <span class="dot"></span>
                    {{ statusLabel }}
                  </span>
                </div>
                <div v-if="auth.user?.created_at" class="flex items-center justify-between mt-1.5">
                  <span>注册时间</span>
                  <span class="font-mono text-[0.65rem] text-[rgb(var(--text-muted))]">
                    {{ new Date(auth.user.created_at).toLocaleDateString() }}
                  </span>
                </div>
              </div>

              <div class="flex-1"></div>

              <button class="pc-logout-btn" @click="showLogoutConfirm = true">
                <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4M16 17l5-5-5-5M21 12H9"/>
                </svg>
                退出登录
              </button>
            </nav>

            <!-- Content -->
            <div class="pc-content">
              <!-- 概览 -->
              <section v-if="section === 'overview'" class="pc-section">
                <h3 class="pc-section-title">概览</h3>
                <p class="pc-section-desc">快速查看账户状态、空间占用与最近操作。</p>

                <div class="pc-stat-grid">
                  <div class="pc-stat-card">
                    <div class="pc-stat-label">笔记数</div>
                    <div class="pc-stat-value">{{ usageStats.notes }}</div>
                    <div class="pc-stat-sub">篇</div>
                  </div>
                  <div class="pc-stat-card">
                    <div class="pc-stat-label">文档数</div>
                    <div class="pc-stat-value">{{ usageStats.docs }}</div>
                    <div class="pc-stat-sub">份</div>
                  </div>
                  <div class="pc-stat-card">
                    <div class="pc-stat-label">已用空间</div>
                    <div class="pc-stat-value">{{ usageStats.used }}</div>
                    <div class="pc-stat-sub">of {{ formatBytes(usageStats.quotaMb * 1024 * 1024) }}</div>
                  </div>
                  <div class="pc-stat-card">
                    <div class="pc-stat-label">角色</div>
                    <div class="pc-stat-value">{{ roleLabel }}</div>
                    <div class="pc-stat-sub">{{ auth.isAdmin ? '可访问管理后台' : '标准用户' }}</div>
                  </div>
                </div>

                <div class="pc-mini-card mt-5">
                  <div class="flex items-center justify-between mb-2">
                    <span class="text-[0.75rem] font-semibold text-[rgb(var(--text-primary))]">空间使用率</span>
                    <span class="text-[0.7rem] font-mono font-semibold" :class="storagePercent > 80 ? 'text-red-500' : 'text-[rgb(var(--brand-600))]'">
                      {{ storagePercent }}%
                    </span>
                  </div>
                  <NProgress
                    type="line"
                    :percentage="storagePercent"
                    :show-indicator="false"
                    :height="6"
                    :border-radius="999"
                    :color="progressColor"
                  />
                  <p class="text-[0.65rem] text-[rgb(var(--text-muted))] mt-1.5 font-mono">
                    {{ storageLabel }}
                  </p>
                </div>
              </section>

              <!-- 空间配额（迁移自 Sidebar） -->
              <section v-else-if="section === 'quota'" class="pc-section">
                <h3 class="pc-section-title">空间配额</h3>
                <p class="pc-section-desc">查看存储用量上限、当前占用与配额详情。</p>

                <div class="pc-quota-card">
                  <div class="flex items-center justify-between mb-3">
                    <span class="text-[0.78rem] font-semibold text-[rgb(var(--text-primary))]">总配额</span>
                    <span class="text-[0.7rem] font-mono text-[rgb(var(--text-muted))]">
                      {{ formatBytes(usageStats.quotaMb * 1024 * 1024) }}
                    </span>
                  </div>
                  <NProgress
                    type="line"
                    :percentage="storagePercent"
                    :show-indicator="false"
                    :height="8"
                    :border-radius="999"
                    :color="progressColor"
                  />
                  <div class="flex items-center justify-between mt-2 text-[0.7rem]">
                    <span class="text-[rgb(var(--text-muted))]">已使用</span>
                    <span class="font-mono font-semibold" :class="storagePercent > 80 ? 'text-red-500' : 'text-[rgb(var(--brand-600))]'">
                      {{ storagePercent }}% · {{ usageStats.used }}
                    </span>
                  </div>
                </div>

                <div class="pc-stat-grid mt-4">
                  <div class="pc-stat-card">
                    <div class="pc-stat-label">📝 笔记</div>
                    <div class="pc-stat-value">{{ usageStats.notes }}</div>
                    <div class="pc-stat-sub">篇</div>
                  </div>
                  <div class="pc-stat-card">
                    <div class="pc-stat-label">📄 文档</div>
                    <div class="pc-stat-value">{{ usageStats.docs }}</div>
                    <div class="pc-stat-sub">份</div>
                  </div>
                  <div class="pc-stat-card">
                    <div class="pc-stat-label">💾 占用</div>
                    <div class="pc-stat-value">{{ usageStats.used }}</div>
                    <div class="pc-stat-sub">总大小</div>
                  </div>
                  <div class="pc-stat-card">
                    <div class="pc-stat-label">📊 上限</div>
                    <div class="pc-stat-value">{{ usageStats.quotaMb }}</div>
                    <div class="pc-stat-sub">MB</div>
                  </div>
                </div>

                <NEmpty v-if="!usagePayload && !usageLoading" description="暂未加载用量数据" class="py-6" />
              </section>

              <!-- 偏好设置（迁移自顶栏） -->
              <section v-else-if="section === 'settings'" class="pc-section">
                <h3 class="pc-section-title">偏好设置</h3>
                <p class="pc-section-desc">个性化语言、外观与快捷操作。</p>

                <div class="pc-settings-list">
                  <div class="pc-setting-row">
                    <div class="pc-setting-info">
                      <div class="pc-setting-label">
                        <span class="pc-setting-icon">🌐</span>
                        界面语言
                      </div>
                      <p class="pc-setting-desc">设置应用显示语言，会自动同步到服务端。</p>
                    </div>
                    <NSelect
                      :value="app.language"
                      size="small"
                      class="!w-36"
                      :options="[
                        { label: '中文（简体）', value: 'zh-CN' },
                        { label: 'English', value: 'en-US' }
                      ]"
                      @update:value="switchLang"
                    />
                  </div>

                  <div class="pc-setting-row">
                    <div class="pc-setting-info">
                      <div class="pc-setting-label">
                        <span class="pc-setting-icon">🎨</span>
                        主题外观
                      </div>
                      <p class="pc-setting-desc">选择浅色、深色或跟随系统。</p>
                    </div>
                    <div class="seg">
                      <button
                        v-for="t in ['light', 'dark', 'system'] as const"
                        :key="t"
                        class="seg-btn"
                        :class="{ 'is-active': app.themeMode === t }"
                        @click="switchTheme(t)"
                      >
                        {{ t === 'light' ? '浅色' : t === 'dark' ? '深色' : '跟随系统' }}
                      </button>
                    </div>
                  </div>

                  <div class="pc-setting-row">
                    <div class="pc-setting-info">
                      <div class="pc-setting-label">
                        <span class="pc-setting-icon">💻</span>
                        工作区布局
                      </div>
                      <p class="pc-setting-desc">侧栏折叠状态会自动保存，刷新后保持。</p>
                    </div>
                    <div class="flex items-center gap-2">
                      <span class="text-[0.7rem] text-[rgb(var(--text-muted))]">自动保存</span>
                      <NSwitch :value="true" disabled size="small" />
                    </div>
                  </div>

                  <div class="pc-setting-row">
                    <div class="pc-setting-info">
                      <div class="pc-setting-label">
                        <span class="pc-setting-icon">⌨️</span>
                        快捷键
                      </div>
                      <p class="pc-setting-desc">提升编辑效率的常用快捷键。</p>
                    </div>
                    <button class="pc-link-btn" @click="showDocs = true">
                      查看完整列表 →
                    </button>
                  </div>
                </div>
              </section>
            </div>
          </div>
        </div>
      </transition>
    </div>
  </transition>

  <!-- 帮助文档子页（占满个人中心） -->
  <HelpDocs v-if="showDocs" @close="showDocs = false" />

  <!-- 退出登录二次确认 -->
  <transition
    enter-active-class="transition-opacity duration-150"
    enter-from-class="opacity-0"
    enter-to-class="opacity-100"
    leave-active-class="transition-opacity duration-100"
    leave-from-class="opacity-100"
    leave-to-class="opacity-0"
  >
    <div v-if="showLogoutConfirm" class="pc-overlay" @click.self="showLogoutConfirm = false">
      <div class="pc-confirm">
        <h4 class="text-[0.95rem] font-bold mb-1.5">确认退出登录？</h4>
        <p class="text-[0.78rem] text-[rgb(var(--text-secondary))] mb-4">您将退出当前账号，需要重新登录才能继续使用。</p>
        <div class="flex justify-end gap-2">
          <NButton size="small" quaternary @click="showLogoutConfirm = false">取消</NButton>
          <NButton size="small" type="error" @click="confirmLogout">确认退出</NButton>
        </div>
      </div>
    </div>
  </transition>
</template>

<style scoped>
.pc-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.55);
  backdrop-filter: blur(6px);
  -webkit-backdrop-filter: blur(6px);
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
}

.pc-modal {
  width: 100%;
  max-width: 880px;
  height: min(640px, calc(100vh - 2rem));
  background: rgb(var(--bg-elevated));
  border-radius: 16px;
  border: 1px solid rgb(var(--border-default));
  box-shadow: 0 24px 64px -8px rgba(0, 0, 0, 0.4);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.pc-header {
  padding: 1.25rem 1.5rem;
  border-bottom: 1px solid rgb(var(--border-subtle));
  display: flex;
  align-items: center;
  gap: 1rem;
  background: linear-gradient(180deg, rgb(var(--brand-500) / 0.04), transparent);
  flex-shrink: 0;
}

.pc-icon-btn {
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

.pc-icon-btn:hover {
  background: rgb(var(--bg-muted));
  color: rgb(var(--text-primary));
  border-color: rgb(var(--border-default));
  transform: rotate(90deg);
}

.pc-body {
  display: flex;
  flex: 1;
  min-height: 0;
}

.pc-nav {
  width: 200px;
  border-right: 1px solid rgb(var(--border-subtle));
  padding: 0.75rem;
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  background: rgb(var(--bg-surface));
  flex-shrink: 0;
}

.pc-nav-item {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  padding: 0.55rem 0.7rem;
  font-size: 0.78rem;
  font-weight: 500;
  border-radius: 8px;
  color: rgb(var(--text-secondary));
  background: transparent;
  border: 0;
  cursor: pointer;
  transition: all 0.15s var(--ease-out);
  text-align: left;
  width: 100%;
}

.pc-nav-item:hover {
  background: rgb(var(--bg-muted));
  color: rgb(var(--text-primary));
}

.pc-nav-item.is-active {
  background: rgb(var(--brand-500) / 0.12);
  color: rgb(var(--brand-700));
}

:global(.dark) .pc-nav-item.is-active {
  color: rgb(var(--brand-300));
  background: rgb(var(--brand-500) / 0.18);
}

.pc-nav-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  flex-shrink: 0;
}

.pc-nav-hint {
  margin-left: auto;
  color: rgb(var(--text-muted));
  font-size: 0.7rem;
}

.pc-nav-divider {
  height: 1px;
  background: rgb(var(--border-subtle));
  margin: 0.5rem 0;
}

.pc-content {
  flex: 1;
  overflow-y: auto;
  padding: 1.5rem 1.75rem;
  min-width: 0;
}

.pc-section-title {
  font-size: 1.05rem;
  font-weight: 700;
  color: rgb(var(--text-primary));
  margin: 0;
  letter-spacing: -0.01em;
}

.pc-section-desc {
  font-size: 0.78rem;
  color: rgb(var(--text-muted));
  margin-top: 0.35rem;
  margin-bottom: 1.5rem;
}

.pc-stat-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 0.75rem;
}

.pc-stat-card {
  padding: 0.9rem 1rem;
  background: linear-gradient(135deg, rgb(var(--bg-muted) / 0.7), rgb(var(--bg-elevated)));
  border: 1px solid rgb(var(--border-subtle));
  border-radius: 12px;
  transition: all 0.2s var(--ease-out);
}

.pc-stat-card:hover {
  transform: translateY(-2px);
  border-color: rgb(var(--brand-500) / 0.3);
  box-shadow: 0 4px 12px -2px rgb(var(--brand-500) / 0.12);
}

.pc-stat-label {
  font-size: 0.7rem;
  color: rgb(var(--text-muted));
  font-weight: 500;
}

.pc-stat-value {
  font-size: 1.4rem;
  font-weight: 700;
  color: rgb(var(--text-primary));
  margin-top: 0.35rem;
  letter-spacing: -0.02em;
}

.pc-stat-sub {
  font-size: 0.65rem;
  color: rgb(var(--text-muted));
  margin-top: 0.15rem;
}

.pc-mini-card {
  padding: 1rem 1.1rem;
  background: rgb(var(--bg-muted) / 0.4);
  border: 1px solid rgb(var(--border-subtle));
  border-radius: 12px;
}

.pc-quota-card {
  padding: 1.25rem 1.4rem;
  background: linear-gradient(135deg, rgb(var(--brand-500) / 0.06), rgb(var(--violet-500) / 0.04));
  border: 1px solid rgb(var(--brand-500) / 0.18);
  border-radius: 14px;
}

.pc-settings-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.pc-setting-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 1rem 1.25rem;
  background: rgb(var(--bg-muted) / 0.3);
  border: 1px solid rgb(var(--border-subtle));
  border-radius: 12px;
  transition: all 0.15s var(--ease-out);
}

.pc-setting-row:hover {
  border-color: rgb(var(--brand-500) / 0.18);
}

.pc-setting-label {
  font-size: 0.85rem;
  font-weight: 600;
  color: rgb(var(--text-primary));
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.pc-setting-icon {
  font-size: 1.1rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  background: rgb(var(--bg-elevated));
  border-radius: 7px;
  border: 1px solid rgb(var(--border-subtle));
}

.pc-setting-desc {
  font-size: 0.7rem;
  color: rgb(var(--text-muted));
  margin-top: 0.25rem;
  margin-bottom: 0;
}

.pc-link-btn {
  background: transparent;
  border: 0;
  color: rgb(var(--brand-600));
  font-size: 0.78rem;
  font-weight: 500;
  cursor: pointer;
  padding: 0.35rem 0.7rem;
  border-radius: 6px;
  transition: all 0.15s var(--ease-out);
}

.pc-link-btn:hover {
  background: rgb(var(--brand-500) / 0.1);
}

.pc-logout-btn {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.6rem 0.85rem;
  font-size: 0.78rem;
  font-weight: 500;
  color: rgb(220 38 38);
  background: transparent;
  border: 1px solid transparent;
  border-radius: 9px;
  cursor: pointer;
  transition: all 0.15s var(--ease-out);
  width: 100%;
  text-align: left;
}

.pc-logout-btn:hover {
  background: rgb(220 38 38 / 0.08);
  border-color: rgb(220 38 38 / 0.18);
}

.pc-confirm {
  background: rgb(var(--bg-elevated));
  border-radius: 14px;
  padding: 1.5rem 1.75rem;
  max-width: 380px;
  width: 100%;
  box-shadow: 0 24px 64px -8px rgba(0, 0, 0, 0.4);
  border: 1px solid rgb(var(--border-default));
}

/* Responsive: stack on small screens */
@media (max-width: 720px) {
  .pc-modal {
    max-width: 100%;
    height: 100%;
    border-radius: 0;
  }
  .pc-nav {
    width: 64px;
    padding: 0.5rem 0.35rem;
  }
  .pc-nav-item {
    justify-content: center;
    padding: 0.6rem 0.4rem;
    font-size: 0;
  }
  .pc-nav-item > span:not(.pc-nav-icon) { display: none; }
  .pc-nav-icon { width: 18px; }
  .pc-nav-hint { display: none; }
  .pc-content { padding: 1rem 1.1rem; }
  .pc-header { padding: 0.85rem 1rem; }
}
</style>
