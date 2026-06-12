export interface UsageSummary {
  note_count: number
  document_count: number
  storage_bytes: number
  ai_requests_today: number
}

export interface User {
  id: number
  username: string
  email: string
  role: 'admin' | 'user'
  status: 'active' | 'disabled'
  storage_quota_mb: number
  note_quota: number
  document_quota: number
  ai_daily_quota: number
  preferred_language: string
  theme: 'light' | 'dark' | 'system'
  created_at: string
  last_login_at?: string
  usage?: UsageSummary
}

export interface LoginResponse {
  access_token: string
  token_type: string
  user: User
}

export interface Note {
  id: number
  title: string
  content: string
  created_at: string
  updated_at: string
}

export interface KnowledgeDocument {
  id: number
  filename: string
  file_type: string
  status: string
  chunk_count: number
  error: string
  file_size: number
  created_at: string
  updated_at: string
}

export interface StreamMeta {
  provider?: string
  reason?: string
  task?: string
  algorithm?: string
  sources?: Array<{
    title: string
    source_type: string
    score: number
    vector_score?: number
    lexical_score?: number
    preview: string
  }>
}

export interface AdminOverview {
  users: number
  admins: number
  disabled_users: number
  notes: number
  documents: number
  storage_bytes: number
  chunks: number
  ai_requests_today: number
}

export interface AdminUser extends User {
  usage: UsageSummary
}

export interface AdminConfig {
  key: string
  value: string
  value_type: string
  category: string
  label: string
  description: string
  is_secret: boolean
  is_public: boolean
  editable: boolean
  updated_at: string
}

export interface AuditLog {
  id: number
  actor_user_id?: number
  actor_name?: string
  action: string
  target_type: string
  target_id: string
  detail: string
  created_at: string
}
