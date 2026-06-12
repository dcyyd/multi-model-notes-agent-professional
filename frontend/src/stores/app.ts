import { defineStore } from 'pinia'
import { darkTheme, type GlobalTheme } from 'naive-ui'
import { request } from '../api/http'
import { i18n } from '../i18n'

export interface PublicSystemInfo {
  app_name: string
  app_version: string
  app_description: string
  supported_languages: string[]
  supported_themes: string[]
}

interface AppState {
  themeMode: 'light' | 'dark' | 'system'
  language: 'zh-CN' | 'en-US'
  systemInfo: PublicSystemInfo | null
}

function prefersDark() {
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches || false
}

export const useAppStore = defineStore('app', {
  state: (): AppState => ({
    themeMode: (localStorage.getItem('theme') as AppState['themeMode']) || 'system',
    language: (localStorage.getItem('lang') as AppState['language']) || 'zh-CN',
    systemInfo: null
  }),
  getters: {
    naiveTheme(state): GlobalTheme | null {
      const dark = state.themeMode === 'dark' || (state.themeMode === 'system' && prefersDark())
      return dark ? darkTheme : null
    },
    isDark(state): boolean {
      return state.themeMode === 'dark' || (state.themeMode === 'system' && prefersDark())
    }
  },
  actions: {
    async fetchPublicInfo() {
      this.systemInfo = await request<PublicSystemInfo>('/api/system/public')
    },
    setTheme(mode: AppState['themeMode']) {
      this.themeMode = mode
      localStorage.setItem('theme', mode)
      document.documentElement.classList.toggle('dark', this.isDark)
    },
    setLanguage(lang: AppState['language']) {
      this.language = lang
      localStorage.setItem('lang', lang)
      i18n.global.locale.value = lang
    },
    applyPreferences() {
      i18n.global.locale.value = this.language
      document.documentElement.classList.toggle('dark', this.isDark)
    }
  }
})
