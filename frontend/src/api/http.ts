import { useAuthStore } from '../stores/auth'

export const API_BASE = import.meta.env.VITE_API_BASE || ''

export async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const auth = useAuthStore()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined)
  }
  if (auth.token) headers.Authorization = `Bearer ${auth.token}`
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  const data = await res.json().catch(() => null)
  if (!res.ok || data?.success === false) {
    throw new Error(data?.detail || data?.message || '请求失败')
  }
  return data.data as T
}

export async function uploadForm<T>(path: string, formData: FormData): Promise<T> {
  const auth = useAuthStore()
  const headers: Record<string, string> = {}
  if (auth.token) headers.Authorization = `Bearer ${auth.token}`
  const res = await fetch(`${API_BASE}${path}`, { method: 'POST', headers, body: formData })
  const data = await res.json().catch(() => null)
  if (!res.ok || data?.success === false) {
    throw new Error(data?.detail || data?.message || '上传失败')
  }
  return data.data as T
}
