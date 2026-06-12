<script setup lang="ts">
import { computed, ref } from 'vue'
import { NInput, NButton, NSpace, useMessage } from 'naive-ui'
import { useI18n } from 'vue-i18n'
import { useAppStore } from '../stores/app'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const app = useAppStore()
const message = useMessage()
const { t } = useI18n()
const mode = ref<'login' | 'register'>('login')
const username = ref('admin')
const email = ref('admin@example.com')
const password = ref('Admin@123456')
const loading = ref(false)
const title = computed(() => app.systemInfo?.app_name || t('app.name'))
const subtitle = computed(() => app.systemInfo?.app_description || t('app.subtitle'))

async function submit() {
  loading.value = true
  try {
    if (mode.value === 'login') {
      await auth.login(username.value, password.value)
      message.success(t('auth.loginSuccess'))
    } else {
      await auth.register(username.value, email.value, password.value)
      message.success(t('auth.registerSuccess'))
    }
  } catch (error: any) {
    message.error(error.message || '操作失败')
  } finally {
    loading.value = false
  }
}

const features = [
  {
    title: 'SSE 流式 AI',
    desc: 'Server-Sent Events 实时输出，模型选择由路由器智能调度',
    icon: 'M13 2L3 14h7l-1 8 10-12h-7l1-8z'
  },
  {
    title: '本地 RAG',
    desc: '嵌入 Chroma 向量库，结合文档检索与生成',
    icon: 'M12 2a10 10 0 100 20 10 10 0 000-20zm-1 5h2v6h-2V7zm0 8h2v2h-2v-2z'
  },
  {
    title: 'RBAC 权限',
    desc: '基于角色的访问控制，admin 与普通用户空间隔离',
    icon: 'M12 1L3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4z'
  }
]
</script>

<template>
  <div class="app-aurora min-h-screen w-full flex items-center justify-center p-4 sm:p-8 bg-[rgb(var(--bg-app))] relative overflow-hidden">
    <!-- Decorative orbs -->
    <div class="absolute top-1/4 -left-32 w-96 h-96 rounded-full bg-brand-500/20 dark:bg-brand-500/10 blur-3xl pointer-events-none"></div>
    <div class="absolute bottom-1/4 -right-32 w-96 h-96 rounded-full bg-violet-500/20 dark:bg-violet-500/10 blur-3xl pointer-events-none"></div>

    <div class="relative grid lg:grid-cols-[1.1fr_440px] gap-10 max-w-6xl w-full items-center">
      <!-- Hero Section -->
      <section class="hidden lg:flex flex-col animate-fade-in">
        <div class="hero-badge mb-7">
          <span class="pulse"></span>
          <span>v{{ app.systemInfo?.app_version || '2.0.0' }} · Embedded Chroma · Async SQLite</span>
        </div>

        <h1 class="text-[3.4rem] leading-[1.05] font-black tracking-tight">
          <span class="block text-[rgb(var(--text-primary))]">{{ title }}</span>
          <span class="block gradient-text mt-2">智能协作 · 创意倍增</span>
        </h1>

        <p class="mt-6 text-base sm:text-lg text-[rgb(var(--text-secondary))] leading-7 max-w-xl">
          {{ subtitle }}。支持权限分离、管理员后台、智能用户空间配额、亮暗主题与国际化。
        </p>

        <div class="stagger grid grid-cols-1 sm:grid-cols-3 gap-3 mt-10 max-w-2xl">
          <div v-for="f in features" :key="f.title" class="glass-card group cursor-default">
            <div class="flex items-center gap-2 mb-2">
              <div class="w-8 h-8 rounded-lg bg-gradient-to-br from-brand-500 to-violet-600 flex items-center justify-center text-white shadow-glow">
                <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor"><path :d="f.icon" /></svg>
              </div>
              <b class="!text-base">{{ f.title }}</b>
            </div>
            <span class="!text-[0.78rem] leading-relaxed">{{ f.desc }}</span>
          </div>
        </div>

        <div class="mt-10 flex items-center gap-6 text-xs text-[rgb(var(--text-muted))]">
          <div class="flex items-center gap-2">
            <span class="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
            <span>服务可用</span>
          </div>
          <div class="flex items-center gap-2">
            <span class="w-1.5 h-1.5 rounded-full bg-brand-500"></span>
            <span>异步事件循环</span>
          </div>
          <div class="flex items-center gap-2">
            <span class="w-1.5 h-1.5 rounded-full bg-violet-500"></span>
            <span>零外部依赖</span>
          </div>
        </div>
      </section>

      <!-- Auth Card -->
      <div class="animate-scale-in">
        <div class="surface-elev p-7 sm:p-8 relative overflow-hidden">
          <!-- Card decoration -->
          <div class="absolute -top-20 -right-20 w-40 h-40 rounded-full bg-gradient-to-br from-brand-500/15 to-violet-500/15 blur-2xl pointer-events-none"></div>

          <header class="mb-6 relative">
            <div class="flex items-center gap-2.5 mb-3">
              <span class="brand-mark">N</span>
              <div class="leading-tight">
                <p class="text-[0.7rem] uppercase tracking-wider text-[rgb(var(--text-muted))] font-semibold">Welcome back</p>
                <h2 class="text-xl font-bold text-[rgb(var(--text-primary))]">{{ title }}</h2>
              </div>
            </div>
            <p class="text-sm text-[rgb(var(--text-secondary))]">{{ t('auth.tip') }}</p>
          </header>

          <!-- Mode Switcher -->
          <div class="seg w-full mb-5">
            <button
              type="button"
              :class="mode === 'login' ? 'is-active' : ''"
              class="flex-1"
              @click="mode = 'login'"
            >
              {{ t('common.login') }}
            </button>
            <button
              type="button"
              :class="mode === 'register' ? 'is-active' : ''"
              class="flex-1"
              @click="mode = 'register'"
            >
              {{ t('common.register') }}
            </button>
          </div>

          <NSpace vertical size="large" class="relative">
            <NInput
              v-model:value="username"
              :placeholder="t('auth.username')"
              size="large"
              round
            />
            <NInput
              v-if="mode === 'register'"
              v-model:value="email"
              :placeholder="t('auth.email')"
              size="large"
              round
            />
            <NInput
              v-model:value="password"
              type="password"
              show-password-on="click"
              :placeholder="t('auth.password')"
              size="large"
              round
              @keyup.enter="submit"
            />

            <NButton
              type="primary"
              block
              size="large"
              :loading="loading"
              class="!h-12 !text-[0.9rem] !font-semibold !rounded-xl shadow-glow"
              @click="submit"
            >
              <span class="flex items-center gap-2">
                {{ mode === 'login' ? t('common.login') : t('common.register') }}
                <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor"><path d="M5 12h14m-7-7l7 7-7 7" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
              </span>
            </NButton>
          </NSpace>

          <div class="flex justify-between items-center mt-6 pt-5 border-t border-[rgb(var(--border-subtle))]">
            <button
              class="text-xs font-medium text-[rgb(var(--text-secondary))] hover:text-[rgb(var(--text-primary))] transition-colors flex items-center gap-1.5"
              @click="app.setLanguage(app.language === 'zh-CN' ? 'en-US' : 'zh-CN')"
            >
              <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 010 20M12 2a15 15 0 000 20"/></svg>
              {{ app.language === 'zh-CN' ? 'English' : '中文' }}
            </button>
            <button
              class="text-xs font-medium text-[rgb(var(--text-secondary))] hover:text-[rgb(var(--text-primary))] transition-colors flex items-center gap-1.5"
              @click="app.setTheme(app.themeMode === 'dark' ? 'light' : 'dark')"
            >
              <svg v-if="app.themeMode === 'dark'" viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>
              <svg v-else viewBox="0 0 24 24" width="13" height="13" fill="currentColor"><path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/></svg>
              {{ app.themeMode === 'dark' ? 'Light' : 'Dark' }}
            </button>
          </div>
        </div>

        <!-- Mobile-only footer -->
        <p class="text-center text-xs text-[rgb(var(--text-muted))] mt-5 lg:hidden">
          {{ subtitle }}
        </p>
      </div>
    </div>
  </div>
</template>
