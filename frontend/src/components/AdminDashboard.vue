<script setup lang="ts">
import { computed, h, onMounted, ref } from 'vue'
import { NCard, NInputNumber, NInput, NButton, NSelect, NSpace, NTag, NAlert, NMenu, NProgress, useDialog, useMessage } from 'naive-ui'
import { useI18n } from 'vue-i18n'
import { useAdminStore } from '../stores/admin'
import { useAuthStore } from '../stores/auth'
import { formatBytes, percent } from '../utils/format'
import type { AdminConfig, AdminUser } from '../api/types'

const admin = useAdminStore()
const auth = useAuthStore()
const message = useMessage()
const dialog = useDialog()
const { t } = useI18n()
const active = ref('overview')
const editingConfig = ref<Record<string, string>>({})

onMounted(() => admin.fetchAll().catch((error) => message.error(error.message)))

const configGroups = computed(() => {
  const groups: Record<string, AdminConfig[]> = {}
  for (const item of admin.configs) {
    if (!groups[item.category]) groups[item.category] = []
    groups[item.category].push(item)
  }
  return groups
})

const overviewCards = computed(() => [
  { label: '用户数', value: admin.overview?.users ?? 0, hint: `Admin ${admin.overview?.admins ?? 0}`, icon: 'M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z' },
  { label: '笔记数', value: admin.overview?.notes ?? 0, hint: 'SQLite notes', icon: 'M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z' },
  { label: '文档数', value: admin.overview?.documents ?? 0, hint: `${admin.overview?.chunks ?? 0} chunks`, icon: 'M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z' },
  { label: '存储', value: formatBytes(admin.overview?.storage_bytes ?? 0), hint: 'local uploads', icon: 'M5 19a2 2 0 01-2-2V7a2 2 0 012-2h4l2 2h4a2 2 0 012 2v1M5 19h14a2 2 0 002-2v-5a2 2 0 00-2-2H9a2 2 0 00-2 2v5a2 2 0 01-2 2z' },
  { label: '今日 AI', value: admin.overview?.ai_requests_today ?? 0, hint: 'SSE requests', icon: 'M13 10V3L4 14h7v7l9-11h-7z' }
])

const featureCards = [
  { title: 'RBAC 权限分离', desc: '管理员 / 普通用户空间完全隔离' },
  { title: '配置中心', desc: '在线修改项目名称、版本、模型参数、RAG 参数' },
  { title: '用户空间配额', desc: '存储 / 笔记 / 文档 / AI 调用独立配额控制' },
  { title: '本地向量库', desc: 'Chroma 持久化 + user_id 命名空间隔离' },
  { title: 'RAG 优化', desc: '结构切片 + 向量召回 + 词法重排' },
  { title: '现代 UI', desc: '亮暗主题 + 国际化 + 响应式设计' }
]

function roleTag(role: string) {
  return role === 'admin' ? 'success' : 'default'
}

function onRoleChange(user: AdminUser, value: string) {
  updateUser(user, { role: value as AdminUser['role'] })
}

function onStatusChange(user: AdminUser, value: string) {
  updateUser(user, { status: value as AdminUser['status'] })
}

function onQuotaChange(user: AdminUser, key: 'storage_quota_mb' | 'note_quota' | 'document_quota' | 'ai_daily_quota', value: number | null) {
  if (value === null || value === undefined) return
  updateUser(user, { [key]: value } as Partial<AdminUser>)
}

async function updateUser(user: AdminUser, payload: Partial<AdminUser>) {
  try {
    await admin.updateUser(user.id, payload)
    message.success('用户已更新')
  } catch (error: any) {
    message.error(error.message)
  }
}

function resetPassword(user: AdminUser) {
  dialog.warning({
    title: `重置 ${user.username} 的密码`,
    content: '确认将该用户密码重置为 12345678？',
    positiveText: '重置',
    negativeText: '取消',
    async onPositiveClick() {
      await admin.resetPassword(user.id, '12345678')
      message.success('密码已重置为 12345678')
    }
  })
}

function deleteUser(user: AdminUser) {
  dialog.warning({
    title: '删除用户',
    content: `确认删除用户 ${user.username}？其笔记、文档记录会级联删除。`,
    positiveText: '删除',
    negativeText: '取消',
    async onPositiveClick() {
      await admin.deleteUser(user.id)
      message.success('已删除用户')
      await admin.fetchAll()
    }
  })
}

async function saveConfig(item: AdminConfig) {
  try {
    await admin.updateConfig(item.key, editingConfig.value[item.key] ?? item.value)
    message.success('配置已保存，部分配置需重新触发操作或重启后完全生效')
  } catch (error: any) {
    message.error(error.message)
  }
}
</script>

<template>
  <div class="h-full grid grid-cols-[260px_1fr] bg-[rgb(var(--bg-app))]">
    <!-- Sidebar -->
    <aside class="border-r border-[rgb(var(--border-subtle))] bg-[rgb(var(--bg-surface))] p-4 flex flex-col">
      <div class="flex items-center gap-2.5 mb-5">
        <div class="brand-mark !w-9 !h-9 !rounded-xl">A</div>
        <div>
          <h2 class="font-bold text-base tracking-tight">{{ t('common.admin') }}</h2>
          <p class="text-[0.7rem] text-[rgb(var(--text-muted))]">Operations Console</p>
        </div>
      </div>

      <NMenu v-model:value="active" class="!bg-transparent" :options="[
        { label: () => h('div', { class: 'flex items-center gap-2' }, [
          h('svg', { viewBox: '0 0 24 24', width: 14, height: 14, fill: 'none', stroke: 'currentColor', 'stroke-width': 2 }, [h('path', { d: 'M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z' })]),
          t('admin.overview')
        ]), key: 'overview' },
        { label: () => h('div', { class: 'flex items-center gap-2' }, [
          h('svg', { viewBox: '0 0 24 24', width: 14, height: 14, fill: 'none', stroke: 'currentColor', 'stroke-width': 2 }, [h('path', { d: 'M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z' })]),
          t('admin.users')
        ]), key: 'users' },
        { label: () => h('div', { class: 'flex items-center gap-2' }, [
          h('svg', { viewBox: '0 0 24 24', width: 14, height: 14, fill: 'none', stroke: 'currentColor', 'stroke-width': 2 }, [h('path', { d: 'M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z' })]),
          t('admin.configs')
        ]), key: 'configs' },
        { label: () => h('div', { class: 'flex items-center gap-2' }, [
          h('svg', { viewBox: '0 0 24 24', width: 14, height: 14, fill: 'none', stroke: 'currentColor', 'stroke-width': 2 }, [h('path', { d: 'M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2' })]),
          t('admin.audit')
        ]), key: 'audit' }
      ]" />

      <NButton
        class="mt-auto"
        block
        :loading="admin.loading"
        @click="admin.fetchAll"
      >
        <span class="inline-flex items-center gap-1.5">
          <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" stroke-linecap="round"/></svg>
          {{ t('common.refresh') }}
        </span>
      </NButton>
    </aside>

    <!-- Main Content -->
    <main class="overflow-y-auto p-6 lg:p-8 custom-scrollbar">
      <!-- Overview -->
      <section v-if="active === 'overview'" class="space-y-6 animate-fade-in">
        <div class="stagger grid grid-cols-2 md:grid-cols-3 xl:grid-cols-5 gap-3">
          <div v-for="card in overviewCards" :key="card.label" class="surface-elev p-4 hover:shadow-pop transition-all">
            <div class="flex items-center justify-between mb-3">
              <span class="text-[0.7rem] uppercase tracking-wider text-[rgb(var(--text-muted))] font-semibold">
                {{ card.label }}
              </span>
              <div class="w-8 h-8 rounded-lg bg-gradient-to-br from-brand-500/15 to-violet-500/15 flex items-center justify-center text-[rgb(var(--brand-500))]">
                <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path :d="card.icon" />
                </svg>
              </div>
            </div>
            <p class="text-2xl font-black tracking-tight text-[rgb(var(--text-primary))]">
              {{ card.value }}
            </p>
            <p class="text-[0.7rem] text-[rgb(var(--text-muted))] mt-1">{{ card.hint }}</p>
          </div>
        </div>

        <NCard :bordered="false" class="!rounded-2xl !shadow-soft">
          <template #header>
            <div class="flex items-center gap-2">
              <span class="brand-mark !w-7 !h-7 !text-[0.7rem] !rounded-lg">Σ</span>
              <div>
                <h3 class="font-bold text-base">架构能力</h3>
                <p class="text-[0.7rem] text-[rgb(var(--text-muted))]">System Capabilities</p>
              </div>
            </div>
          </template>
          <div class="stagger grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
            <div v-for="f in featureCards" :key="f.title" class="feature-card">
              <b class="!text-[0.9rem] !mb-1 !block">{{ f.title }}</b>
              <span class="!text-[0.75rem]">{{ f.desc }}</span>
            </div>
          </div>
        </NCard>
      </section>

      <!-- Users -->
      <section v-else-if="active === 'users'" class="space-y-4 animate-fade-in">
        <NCard :bordered="false" class="!rounded-2xl">
          <template #header>
            <div class="flex items-center justify-between">
              <div class="flex items-center gap-2">
                <span class="brand-mark !w-7 !h-7 !text-[0.7rem] !rounded-lg">U</span>
                <div>
                  <h3 class="font-bold text-base">专业化用户管理</h3>
                  <p class="text-[0.7rem] text-[rgb(var(--text-muted))]">{{ admin.users.length }} accounts</p>
                </div>
              </div>
            </div>
          </template>

          <div class="space-y-3 stagger">
            <div
              v-for="user in admin.users"
              :key="user.id"
              class="rounded-2xl border border-[rgb(var(--border-subtle))] bg-[rgb(var(--bg-surface))] p-4 hover:shadow-elev transition-all"
            >
              <div class="flex flex-wrap items-start justify-between gap-3">
                <div class="flex items-center gap-3 min-w-0">
                  <div class="w-10 h-10 rounded-xl bg-gradient-to-br from-brand-500 to-violet-600 flex items-center justify-center text-white text-sm font-bold flex-shrink-0">
                    {{ user.username.slice(0, 2).toUpperCase() }}
                  </div>
                  <div class="min-w-0">
                    <div class="flex items-center gap-2 flex-wrap">
                      <b class="text-[0.9rem]">{{ user.username }}</b>
                      <NTag size="small" round :type="roleTag(user.role)">{{ user.role }}</NTag>
                      <NTag size="small" round :type="user.status === 'active' ? 'info' : 'error'">{{ user.status }}</NTag>
                    </div>
                    <p class="text-[0.72rem] text-[rgb(var(--text-muted))] mt-0.5 truncate">{{ user.email }} · {{ user.created_at }}</p>
                  </div>
                </div>
                <NSpace>
                  <NSelect
                    size="small"
                    class="!w-24"
                    :value="user.role"
                    :options="[{label:'user',value:'user'},{label:'admin',value:'admin'}]"
                    :disabled="user.id === auth.user?.id"
                    @update:value="(v: string) => onRoleChange(user, v)"
                  />
                  <NSelect
                    size="small"
                    class="!w-28"
                    :value="user.status"
                    :options="[{label:'active',value:'active'},{label:'disabled',value:'disabled'}]"
                    @update:value="(v: string) => onStatusChange(user, v)"
                  />
                  <NButton size="small" @click="resetPassword(user)">重置密码</NButton>
                  <NButton size="small" type="error" ghost :disabled="user.id === auth.user?.id" @click="deleteUser(user)">删除</NButton>
                </NSpace>
              </div>
              <div class="grid md:grid-cols-4 gap-3 mt-4 pt-4 border-t border-[rgb(var(--border-subtle))]">
                <div>
                  <span class="quota-label">存储 MB</span>
                  <NInputNumber size="small" :value="user.storage_quota_mb" :min="1" class="!w-full mt-1" @update:value="(v: number | null) => onQuotaChange(user, 'storage_quota_mb', v)" />
                  <NProgress class="mt-2" type="line" :percentage="percent(user.usage.storage_bytes, user.storage_quota_mb * 1024 * 1024)" :show-indicator="false" :height="4" :border-radius="999" />
                  <span class="text-[0.7rem] text-[rgb(var(--text-muted))]">{{ formatBytes(user.usage.storage_bytes) }}</span>
                </div>
                <div>
                  <span class="quota-label">笔记数</span>
                  <NInputNumber size="small" :value="user.note_quota" :min="1" class="!w-full mt-1" @update:value="(v: number | null) => onQuotaChange(user, 'note_quota', v)" />
                  <span class="text-[0.7rem] text-[rgb(var(--text-muted))] mt-2 block">已用 {{ user.usage.note_count }}</span>
                </div>
                <div>
                  <span class="quota-label">文档数</span>
                  <NInputNumber size="small" :value="user.document_quota" :min="1" class="!w-full mt-1" @update:value="(v: number | null) => onQuotaChange(user, 'document_quota', v)" />
                  <span class="text-[0.7rem] text-[rgb(var(--text-muted))] mt-2 block">已用 {{ user.usage.document_count }}</span>
                </div>
                <div>
                  <span class="quota-label">每日 AI</span>
                  <NInputNumber size="small" :value="user.ai_daily_quota" :min="0" class="!w-full mt-1" @update:value="(v: number | null) => onQuotaChange(user, 'ai_daily_quota', v)" />
                  <span class="text-[0.7rem] text-[rgb(var(--text-muted))] mt-2 block">今日 {{ user.usage.ai_requests_today }}</span>
                </div>
              </div>
            </div>
          </div>
        </NCard>
      </section>

      <!-- Configs -->
      <section v-else-if="active === 'configs'" class="space-y-5 animate-fade-in">
        <div class="flex items-start gap-3 p-4 rounded-2xl border border-brand-500/20 bg-brand-500/5">
          <span class="brand-mark !w-8 !h-8 !text-[0.7rem] !rounded-lg flex-shrink-0">i</span>
          <div>
            <p class="font-semibold text-[0.9rem]">系统配置中心</p>
            <p class="text-[0.78rem] text-[rgb(var(--text-secondary))] mt-0.5">
              后台配置会写入 SQLite 的 system_configs 表。API Key、模型、项目名称、版本、RAG 参数、默认配额均可在线修改；部分底层路径类配置为了安全不可编辑。
            </p>
          </div>
        </div>

        <NCard
          v-for="(items, category) in configGroups"
          :key="category"
          :bordered="false"
          class="!rounded-2xl"
        >
          <template #header>
            <span class="quota-label !text-[0.7rem]">{{ String(category).toUpperCase() }}</span>
          </template>
          <div class="grid md:grid-cols-2 gap-3">
            <div
              v-for="item in items"
              :key="item.key"
              class="p-3.5 rounded-xl bg-[rgb(var(--bg-muted))] border border-[rgb(var(--border-subtle))]"
            >
              <div class="flex justify-between gap-3 mb-2.5">
                <div class="min-w-0">
                  <b class="text-[0.85rem]">{{ item.label || item.key }}</b>
                  <p class="text-[0.7rem] text-[rgb(var(--text-muted))] font-mono">{{ item.key }} · {{ item.value_type }}</p>
                </div>
                <NTag size="small" round :type="item.editable ? 'success' : 'default'">
                  {{ item.editable ? 'editable' : 'locked' }}
                </NTag>
              </div>
              <NInput
                v-model:value="editingConfig[item.key]"
                :default-value="item.value"
                :type="item.is_secret ? 'password' : 'text'"
                :disabled="!item.editable"
                size="small"
                class="!rounded-lg"
              />
              <NButton class="!mt-2.5" size="small" type="primary" :disabled="!item.editable" @click="saveConfig(item)">保存</NButton>
            </div>
          </div>
        </NCard>
      </section>

      <!-- Audit -->
      <section v-else class="animate-fade-in">
        <NCard :bordered="false" class="!rounded-2xl">
          <template #header>
            <div class="flex items-center gap-2">
              <span class="brand-mark !w-7 !h-7 !text-[0.7rem] !rounded-lg">L</span>
              <h3 class="font-bold text-base">审计日志</h3>
            </div>
          </template>
          <div class="space-y-2 stagger">
            <div
              v-for="log in admin.logs"
              :key="log.id"
              class="p-3 rounded-xl bg-[rgb(var(--bg-muted))] border border-[rgb(var(--border-subtle))] text-sm"
            >
              <div class="flex items-center gap-2 flex-wrap">
                <span class="pill pill-info">{{ log.action }}</span>
                <span class="text-[0.78rem] text-[rgb(var(--text-secondary))]">
                  {{ log.actor_name || 'system' }} · {{ log.target_type }}#{{ log.target_id }} · {{ log.created_at }}
                </span>
              </div>
              <p class="text-[0.78rem] text-[rgb(var(--text-muted))] mt-1.5">{{ log.detail }}</p>
            </div>
          </div>
        </NCard>
      </section>
    </main>
  </div>
</template>
