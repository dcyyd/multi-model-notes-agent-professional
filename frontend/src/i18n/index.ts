import { createI18n } from 'vue-i18n'

export const messages = {
  'zh-CN': {
    app: {
      name: '多模型智能协作笔记系统',
      subtitle: '私有知识库 · 多模型调度 · SSE 流式 AI'
    },
    common: {
      login: '登录', register: '注册', logout: '退出', save: '保存', delete: '删除', cancel: '取消', confirm: '确认', refresh: '刷新', search: '搜索', loading: '加载中', admin: '管理后台', workspace: '工作台', settings: '设置'
    },
    auth: {
      username: '用户名或邮箱 / 注册用户名', email: '邮箱', password: '密码，至少6位', loginSuccess: '登录成功', registerSuccess: '注册成功', tip: '首次启动会自动创建管理员，请登录后及时修改密码。'
    },
    notes: { new: '新建笔记', empty: '暂无笔记', editorHint: 'Tiptap 编辑器 · 自动保存 · 保存后自动进入本地 Chroma', quota: '空间配额', wordCount: '字数', reading: '分钟阅读', saved: '已保存', saving: '保存中', saveError: '保存失败', synced: '已同步', syncing: '同步中', syncError: '同步失败', focusMode: '专注模式', shortcuts: '快捷键', export: '导出', exported: '已导出' },
    editor: { bold: '加粗', italic: '斜体', strike: '删除线', code: '行内代码', codeBlock: '代码块', quote: '引用', ul: '无序列表', ol: '有序列表', h1: '一级标题', h2: '二级标题', h3: '三级标题', hr: '分割线', undo: '撤销', redo: '重做', exportMd: 'Markdown', exportHtml: 'HTML', exportText: '纯文本', apply: '应用结果', close: '关闭' },
    ai: { panel: 'AI 工作台', rag: 'RAG 问答', polish: '润色', continue: '续写', summarize: '总结', translate: '翻译', ask: '流式提问', modelAuto: '自动调度', source: '检索来源' },
    admin: { overview: '系统概览', users: '用户管理', configs: '系统配置', audit: '审计日志', role: '角色', status: '状态', quota: '配额', usage: '使用量' }
  },
  'en-US': {
    app: { name: 'Multi-Model Collaborative Notes', subtitle: 'Private KB · Model Router · SSE Streaming AI' },
    common: { login: 'Login', register: 'Register', logout: 'Logout', save: 'Save', delete: 'Delete', cancel: 'Cancel', confirm: 'Confirm', refresh: 'Refresh', search: 'Search', loading: 'Loading', admin: 'Admin', workspace: 'Workspace', settings: 'Settings' },
    auth: { username: 'Username or email / new username', email: 'Email', password: 'Password, at least 6 chars', loginSuccess: 'Logged in', registerSuccess: 'Registered', tip: 'A default admin is created on first start. Please change it after login.' },
    notes: { new: 'New Note', empty: 'No notes', editorHint: 'Tiptap editor · Auto save · Auto index into local Chroma', quota: 'Workspace Quota', wordCount: 'Words', reading: 'min read', saved: 'Saved', saving: 'Saving', saveError: 'Save failed', synced: 'Synced', syncing: 'Syncing', syncError: 'Sync failed', focusMode: 'Focus Mode', shortcuts: 'Shortcuts', export: 'Export', exported: 'Exported' },
    editor: { bold: 'Bold', italic: 'Italic', strike: 'Strikethrough', code: 'Inline code', codeBlock: 'Code block', quote: 'Quote', ul: 'Bullet list', ol: 'Numbered list', h1: 'Heading 1', h2: 'Heading 2', h3: 'Heading 3', hr: 'Divider', undo: 'Undo', redo: 'Redo', exportMd: 'Markdown', exportHtml: 'HTML', exportText: 'Plain text', apply: 'Apply result', close: 'Close' },
    ai: { panel: 'AI Workspace', rag: 'RAG Chat', polish: 'Polish', continue: 'Continue', summarize: 'Summarize', translate: 'Translate', ask: 'Ask with SSE', modelAuto: 'Auto Router', source: 'Sources' },
    admin: { overview: 'Overview', users: 'Users', configs: 'System Configs', audit: 'Audit Logs', role: 'Role', status: 'Status', quota: 'Quota', usage: 'Usage' }
  }
}

export const i18n = createI18n({
  legacy: false,
  locale: localStorage.getItem('lang') || 'zh-CN',
  fallbackLocale: 'zh-CN',
  messages
})
