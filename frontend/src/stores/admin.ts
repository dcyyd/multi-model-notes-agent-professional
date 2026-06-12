import { defineStore } from 'pinia'
import { request } from '../api/http'
import type { AdminConfig, AdminOverview, AdminUser, AuditLog } from '../api/types'

interface AdminState {
  overview: AdminOverview | null
  users: AdminUser[]
  configs: AdminConfig[]
  logs: AuditLog[]
  loading: boolean
}

export const useAdminStore = defineStore('admin', {
  state: (): AdminState => ({ overview: null, users: [], configs: [], logs: [], loading: false }),
  actions: {
    async fetchAll() {
      this.loading = true
      try {
        const [overview, users, configs, logs] = await Promise.all([
          request<AdminOverview>('/api/admin/overview'),
          request<AdminUser[]>('/api/admin/users'),
          request<AdminConfig[]>('/api/admin/configs'),
          request<AuditLog[]>('/api/admin/audit-logs')
        ])
        this.overview = overview
        this.users = users
        this.configs = configs
        this.logs = logs
      } finally {
        this.loading = false
      }
    },
    async updateUser(id: number, payload: Partial<AdminUser>) {
      const user = await request<AdminUser>(`/api/admin/users/${id}`, { method: 'PUT', body: JSON.stringify(payload) })
      const index = this.users.findIndex((item) => item.id === id)
      if (index >= 0) this.users[index] = user
      return user
    },
    async deleteUser(id: number) {
      await request<boolean>(`/api/admin/users/${id}`, { method: 'DELETE' })
      this.users = this.users.filter((item) => item.id !== id)
    },
    async resetPassword(id: number, password: string) {
      await request<boolean>(`/api/admin/users/${id}/reset-password`, { method: 'POST', body: JSON.stringify({ password }) })
    },
    async updateConfig(key: string, value: string) {
      const config = await request<AdminConfig>(`/api/admin/configs/${key}`, { method: 'PUT', body: JSON.stringify({ value }) })
      const index = this.configs.findIndex((item) => item.key === key)
      if (index >= 0) this.configs[index] = config
    }
  }
})
