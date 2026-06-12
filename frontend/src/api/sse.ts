import { API_BASE } from './http'
import { useAuthStore } from '../stores/auth'

export interface StreamCallbacks {
  onMeta?: (data: any) => void
  onToken?: (token: string) => void
  onDone?: () => void
  onError?: (message: string) => void
}

function parseEvent(raw: string): { event: string; data: any } | null {
  const lines = raw.split('\n')
  let event = 'message'
  let data = ''
  for (const line of lines) {
    if (line.startsWith('event:')) event = line.slice(6).trim()
    if (line.startsWith('data:')) data += line.slice(5).trim()
  }
  if (!data) return null
  try {
    return { event, data: JSON.parse(data) }
  } catch {
    return { event, data }
  }
}

export async function streamPost(path: string, payload: unknown, callbacks: StreamCallbacks, retries = 1): Promise<void> {
  const auth = useAuthStore()
  let attempt = 0
  while (attempt <= retries) {
    try {
      const res = await fetch(`${API_BASE}${path}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${auth.token}`
        },
        body: JSON.stringify(payload)
      })
      if (!res.ok || !res.body) throw new Error(`SSE 请求失败：${res.status}`)
      const reader = res.body.getReader()
      const decoder = new TextDecoder('utf-8')
      let buffer = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const parts = buffer.split('\n\n')
        buffer = parts.pop() || ''
        for (const part of parts) {
          const parsed = parseEvent(part)
          if (!parsed) continue
          if (parsed.event === 'meta') callbacks.onMeta?.(parsed.data)
          if (parsed.event === 'token') callbacks.onToken?.(parsed.data.token || '')
          if (parsed.event === 'done') callbacks.onDone?.()
          if (parsed.event === 'error') throw new Error(parsed.data.message || '流式输出失败')
        }
      }
      callbacks.onDone?.()
      return
    } catch (error: any) {
      attempt += 1
      if (attempt > retries) {
        callbacks.onError?.(error?.message || 'SSE 连接失败')
        return
      }
      await new Promise((resolve) => setTimeout(resolve, 600 * attempt))
    }
  }
}
