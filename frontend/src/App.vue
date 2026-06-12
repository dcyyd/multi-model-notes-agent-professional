<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { NConfigProvider, NDialogProvider, NGlobalStyle, NMessageProvider, NNotificationProvider, zhCN, enUS, dateZhCN, dateEnUS } from 'naive-ui'
import AuthView from './components/AuthView.vue'
import LayoutShell from './components/LayoutShell.vue'
import { useAppStore } from './stores/app.js'
import { useAuthStore } from './stores/auth.js'

const app = useAppStore()
const auth = useAuthStore()
const theme = computed(() => app.naiveTheme)
const locale = computed(() => (app.language === 'en-US' ? enUS : zhCN))
const dateLocale = computed(() => (app.language === 'en-US' ? dateEnUS : dateZhCN))

onMounted(async () => {
  app.applyPreferences()
  await app.fetchPublicInfo().catch(() => undefined)
  if (auth.token) await auth.fetchMe().catch(() => auth.logout())
})
</script>

<template>
  <NConfigProvider :theme="theme" :locale="locale" :date-locale="dateLocale">
    <NGlobalStyle />
    <NNotificationProvider>
      <NDialogProvider>
        <NMessageProvider>
          <AuthView v-if="!auth.token" />
          <LayoutShell v-else />
        </NMessageProvider>
      </NDialogProvider>
    </NNotificationProvider>
  </NConfigProvider>
</template>
