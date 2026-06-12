import { defineStore } from 'pinia'
import { request } from '../api/http'
import type { LoginResponse, User } from '../api/types'
import { useAppStore } from './app'

interface AuthState {
  token: string
  user: User | null
}

export const useAuthStore = defineStore('auth', {
  state: (): AuthState => ({
    token: localStorage.getItem('token') || '',
    user: JSON.parse(localStorage.getItem('user') || 'null')
  }),
  getters: {
    isAdmin: (state) => state.user?.role === 'admin'
  },
  actions: {
    setSession(data: LoginResponse) {
      this.token = data.access_token
      this.user = data.user
      localStorage.setItem('token', this.token)
      localStorage.setItem('user', JSON.stringify(this.user))
      const app = useAppStore()
      if (data.user.theme) app.setTheme(data.user.theme)
      if (data.user.preferred_language === 'en-US' || data.user.preferred_language === 'zh-CN') app.setLanguage(data.user.preferred_language)
    },
    async login(username_or_email: string, password: string) {
      const data = await request<LoginResponse>('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username_or_email, password })
      })
      this.setSession(data)
    },
    async register(username: string, email: string, password: string) {
      const data = await request<LoginResponse>('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify({ username, email, password })
      })
      this.setSession(data)
    },
    async fetchMe() {
      if (!this.token) return
      const data = await request<User>('/api/auth/me')
      this.user = data
      localStorage.setItem('user', JSON.stringify(this.user))
    },
    async updatePreferences(payload: { preferred_language?: string; theme?: string }) {
      const data = await request<User>('/api/auth/preferences', { method: 'PUT', body: JSON.stringify(payload) })
      this.user = data
      localStorage.setItem('user', JSON.stringify(this.user))
    },
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    }
  }
})
