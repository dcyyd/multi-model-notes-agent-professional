<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { EditorContent, useEditor } from '@tiptap/vue-3'
import StarterKit from '@tiptap/starter-kit'
import Placeholder from '@tiptap/extension-placeholder'
import Highlight from '@tiptap/extension-highlight'
import Underline from '@tiptap/extension-underline'
import Link from '@tiptap/extension-link'
import Image from '@tiptap/extension-image'
import TaskList from '@tiptap/extension-task-list'
import TaskItem from '@tiptap/extension-task-item'
import Table from '@tiptap/extension-table'
import TableRow from '@tiptap/extension-table-row'
import TableHeader from '@tiptap/extension-table-header'
import TableCell from '@tiptap/extension-table-cell'
import { useMessage, NButton, NEmpty, NTooltip, NInput, NModal, NInputNumber } from 'naive-ui'
import { useI18n } from 'vue-i18n'
import { streamPost } from '../api/sse'
import { debounce } from '../composables/useDebounce'
import { useNotesStore } from '../stores/notes'
import type { StreamMeta } from '../api/types'

const notes = useNotesStore()
const message = useMessage()
const { t } = useI18n()

// ========== State ==========
const aiOutput = ref('')
const aiMeta = ref<StreamMeta>({})
const aiLoading = ref(false)
const currentTitle = ref('')
const selectedTask = ref<'polish' | 'continue' | 'summarize' | 'translate'>('polish')
const activeNote = computed(() => notes.activeNote)
const activeNoteId = computed(() => activeNote.value?.id ?? null)

// Editor state
const saveState = ref<'idle' | 'saving' | 'saved' | 'error'>('idle')
const lastSavedAt = ref<Date | null>(null)
const wordCount = ref(0)
const charCount = ref(0)
const readingMinutes = ref(0)
const focusMode = ref(false)
type WidthMode = 'compact' | 'standard' | 'wide' | 'full'
const widthMode = ref<WidthMode>('wide')

// Insert modal state
const insertModal = ref<null | 'link' | 'image' | 'table'>(null)
const linkUrl = ref('')
const linkText = ref('')
const imageUrl = ref('')
const imageAlt = ref('')
const fileInputRef = ref<HTMLInputElement | null>(null)
const showShortcuts = ref(false)

// 表格配置
const tableRows = ref(3)
const tableCols = ref(3)
const tableWithHeader = ref(true)

// 4 个布局模式的 max-width (px) —— 紧凑 < 标准 < 宽屏 <= 全宽
// 基于阅读体验：60-75 字符/行为最佳阅读宽度，约 600-720px
const WIDTH_MAP: Record<WidthMode, string> = {
  compact:  '600px',   // 紧凑：聚焦核心文本
  standard: '760px',   // 标准：常规阅读舒适区
  wide:     '960px',   // 宽屏：多列预览/对比
  full:     'none'     // 全宽：撑满父容器
}

const widthClass = computed<Record<string, string>>(() => {
  // 关键：始终声明 width: 100%，让 max-width 能在 flex item 上生效
  const style: Record<string, string> = { width: '100%' }
  if (focusMode.value) {
    style.maxWidth = '720px'
    return style
  }
  style.maxWidth = WIDTH_MAP[widthMode.value]
  return style
})

const widthOptions: { key: WidthMode; tip: string; label: string; icon: string }[] = [
  { key: 'compact', tip: '紧凑 (600px)', label: '紧凑', icon: 'M4 6h10M4 12h16M4 18h8' },
  { key: 'standard', tip: '标准 (760px)', label: '标准', icon: 'M3 6h18M3 12h12M3 18h18' },
  { key: 'wide', tip: '宽屏 (960px)', label: '宽屏', icon: 'M2 6h20M2 12h16M2 18h20' },
  { key: 'full', tip: '全宽 (铺满)', label: '全宽', icon: 'M2 4h20v16H2z' }
]

// ========== Editor ==========
const editor = useEditor({
  extensions: [
    StarterKit.configure({
      heading: { levels: [1, 2, 3] },
      codeBlock: { HTMLAttributes: { class: 'tt-code-block' } },
      blockquote: { HTMLAttributes: { class: 'tt-quote' } }
    }),
    Underline,
    Highlight.configure({ multicolor: false }),
    Placeholder.configure({ placeholder: '开始写作或按 / 召唤命令…' }),
    Link.configure({
      openOnClick: false,
      autolink: true,
      HTMLAttributes: { class: 'tt-link', rel: 'noopener noreferrer', target: '_blank' }
    }),
    Image.configure({
      HTMLAttributes: { class: 'tt-image' },
      allowBase64: true
    }),
    TaskList.configure({ HTMLAttributes: { class: 'tt-tasklist' } }),
    TaskItem.configure({ nested: true, HTMLAttributes: { class: 'tt-taskitem' } }),
    Table.configure({ resizable: false, HTMLAttributes: { class: 'tt-table' } }),
    TableRow,
    TableHeader,
    TableCell
  ],
  content: '<p></p>',
  editorProps: {
    attributes: { class: 'focus:outline-none tt-prose' }
  },
  onUpdate: ({ editor }) => {
    autoSave(editor.getHTML())
    updateStats(editor.getText())
  }
})

function updateStats(text: string) {
  const plain = text.replace(/\s+/g, ' ').trim()
  charCount.value = plain.length
  // Chinese-aware word count: count CJK chars individually, latin words by spaces
  const cjkChars = (plain.match(/[一-鿿]/g) || []).length
  const latinWords = (plain.replace(/[一-鿿]/g, ' ').match(/[A-Za-z0-9]+/g) || []).length
  wordCount.value = cjkChars + latinWords
  // Reading time: ~300 cn/min, ~250 en/min
  const minutes = cjkChars / 300 + latinWords / 250
  readingMinutes.value = Math.max(1, Math.ceil(minutes))
}

const performSave = async (html: string) => {
  if (!activeNote.value) return
  saveState.value = 'saving'
  try {
    const title = extractTitle(html) || currentTitle.value || '未命名笔记'
    await notes.updateNote(activeNote.value.id, { title, content: html })
    saveState.value = 'saved'
    lastSavedAt.value = new Date()
  } catch (e) {
    saveState.value = 'error'
  }
}

const autoSave = debounce(performSave, 900)

watch(
  () => activeNoteId.value,
  async () => {
    if (!editor.value || !activeNote.value) return
    currentTitle.value = activeNote.value.title
    editor.value.commands.setContent(activeNote.value.content || '<p></p>', false)
    updateStats(editor.value.getText())
    saveState.value = 'idle'
    await nextTick()
  },
  { immediate: true }
)

onMounted(() => {
  window.addEventListener('keydown', onKey)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKey)
})

function onKey(e: KeyboardEvent) {
  // Cmd/Ctrl + S => flush save
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 's') {
    e.preventDefault()
    if (editor.value) performSave(editor.value.getHTML())
  }
  // Esc => exit focus
  if (e.key === 'Escape' && focusMode.value) {
    focusMode.value = false
  }
}

function extractTitle(html: string) {
  const match = html.match(/<h1[^>]*>(.*?)<\/h1>|<p[^>]*>(.*?)<\/p>/i)
  const raw = (match?.[1] || match?.[2] || '').replace(/<[^>]+>/g, '').trim()
  return raw.slice(0, 80)
}

// ========== AI Tasks ==========
async function runAI(task: 'polish' | 'continue' | 'summarize' | 'translate') {
  if (!editor.value) return
  selectedTask.value = task
  aiOutput.value = ''
  aiMeta.value = {}
  aiLoading.value = true
  const selected = window.getSelection()?.toString() || ''
  const content = editor.value.getText()
  await streamPost(
    '/api/ai/editor/stream',
    { task, content, selected_text: selected, target_language: '英文', model: 'auto' },
    {
      onMeta: (meta) => (aiMeta.value = meta),
      onToken: (token) => {
        if (task === 'continue') editor.value?.chain().focus().insertContent(token).run()
        aiOutput.value += token
      },
      onDone: () => (aiLoading.value = false),
      onError: (msg) => {
        aiLoading.value = false
        message.error(msg)
      }
    },
    1
  )
}

function applyAIOutput() {
  if (!editor.value || !aiOutput.value) return
  if (selectedTask.value === 'continue') {
    message.info('续写内容已实时插入正文')
    return
  }
  editor.value.commands.insertContent(`<p>${aiOutput.value.replace(/\n/g, '<br>')}</p>`)
  message.success('已插入 AI 结果')
  editor.value.commands.focus('end')
}

// ========== Toolbar Actions ==========
const tasks = [
  { key: 'polish' as const, label: '润色', icon: 'M5 13l4 4L19 7' },
  { key: 'continue' as const, label: '续写', icon: 'M12 5v14M5 12h14' },
  { key: 'summarize' as const, label: '总结', icon: 'M4 6h16M4 12h10M4 18h16' },
  { key: 'translate' as const, label: '翻译', icon: 'M3 5h12M9 3v2M5 5c0 6 6 8 10 8M11 21l4-10 4 10M12 17h6' }
]

const tools = computed(() => {
  if (!editor.value) return []
  type ToolItem = { key: string; tip: string; icon: string; active: boolean; action: () => unknown; disabled?: boolean }
  const groups: { group: string; items: ToolItem[] }[] = [
    {
      group: 'history',
      items: [
        { key: 'undo', tip: '撤销 (⌘Z)', icon: 'M3 7v6h6M3 13a9 9 0 1 0 3-7l-3 4', active: false, action: () => editor.value?.chain().focus().undo().run(), disabled: !editor.value.can().undo() },
        { key: 'redo', tip: '重做 (⌘⇧Z)', icon: 'M21 7v6h-6M21 13a9 9 0 1 1-3-7l3 4', active: false, action: () => editor.value?.chain().focus().redo().run(), disabled: !editor.value.can().redo() }
      ]
    },
    {
      group: 'heading',
      items: [
        { key: 'h1', tip: '一级标题', icon: 'M5 4v16M19 4v16M5 12h14', active: editor.value.isActive('heading', { level: 1 }), action: () => editor.value?.chain().focus().toggleHeading({ level: 1 }).run() },
        { key: 'h2', tip: '二级标题', icon: 'M5 4v16M15 4v16M5 12h10M17 8h4M19 8v12', active: editor.value.isActive('heading', { level: 2 }), action: () => editor.value?.chain().focus().toggleHeading({ level: 2 }).run() },
        { key: 'h3', tip: '三级标题', icon: 'M5 4v16M13 4v16M5 12h8M17 12h2v8h2M17 16h4', active: editor.value.isActive('heading', { level: 3 }), action: () => editor.value?.chain().focus().toggleHeading({ level: 3 }).run() }
      ]
    },
    {
      group: 'inline',
      items: [
        { key: 'bold', tip: '加粗 (⌘B)', icon: 'M6 4h7a4 4 0 0 1 0 8H6V4zM6 12h8a4 4 0 0 1 0 8H6v-8z', active: editor.value.isActive('bold'), action: () => editor.value?.chain().focus().toggleBold().run() },
        { key: 'italic', tip: '斜体 (⌘I)', icon: 'M19 4h-9M14 20H5M15 4L9 20', active: editor.value.isActive('italic'), action: () => editor.value?.chain().focus().toggleItalic().run() },
        { key: 'underline', tip: '下划线 (⌘U)', icon: 'M6 4v8a6 6 0 0 0 12 0V4M4 20h16', active: editor.value.isActive('underline'), action: () => editor.value?.chain().focus().toggleUnderline().run() },
        { key: 'strike', tip: '删除线', icon: 'M16 4H9a3 3 0 0 0-2.83 4M14 12a4 4 0 0 1 0 8H6M4 12h16', active: editor.value.isActive('strike'), action: () => editor.value?.chain().focus().toggleStrike().run() },
        { key: 'highlight', tip: '高亮标记', icon: 'M9 11l-6 6 4 4 6-6M14 6l4 4M5 19l-2 2M14 6l-9 9M19 4l1 1', active: editor.value.isActive('highlight'), action: () => editor.value?.chain().focus().toggleHighlight().run() },
        { key: 'code', tip: '行内代码', icon: 'M8 18l-6-6 6-6M16 6l6 6-6 6', active: editor.value.isActive('code'), action: () => editor.value?.chain().focus().toggleCode().run() }
      ]
    },
    {
      group: 'block',
      items: [
        { key: 'quote', tip: '引用块', icon: 'M3 21c0-6 9-7 9-7V5a5 5 0 0 0-10 0M21 21c0-6-9-7-9-7V5a5 5 0 0 1 10 0', active: editor.value.isActive('blockquote'), action: () => editor.value?.chain().focus().toggleBlockquote().run() },
        { key: 'ul', tip: '无序列表', icon: 'M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01', active: editor.value.isActive('bulletList'), action: () => editor.value?.chain().focus().toggleBulletList().run() },
        { key: 'ol', tip: '有序列表', icon: 'M10 6h11M10 12h11M10 18h11M4 6h1v4M4 10h2M6 18H4c0-1 2-2 2-3s-1-1.5-2-1', active: editor.value.isActive('orderedList'), action: () => editor.value?.chain().focus().toggleOrderedList().run() },
        { key: 'tasklist', tip: '任务列表', icon: 'M3 5h13M3 12h13M3 19h13M16 4l2 2 4-4M16 11l2 2 4-4M16 18l2 2 4-4', active: editor.value.isActive('taskList'), action: () => editor.value?.chain().focus().toggleTaskList().run() },
        { key: 'codeblock', tip: '代码块', icon: 'M16 18l6-6-6-6M8 6l-6 6 6 6M14 4l-4 16', active: editor.value.isActive('codeBlock'), action: () => editor.value?.chain().focus().toggleCodeBlock().run() },
        { key: 'hr', tip: '分割线', icon: 'M3 12h18', active: false, action: () => editor.value?.chain().focus().setHorizontalRule().run() }
      ]
    },
    {
      group: 'insert',
      items: [
        { key: 'link', tip: '插入 / 编辑链接', icon: 'M10 13a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.5 1.5M14 11a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.5-1.5', active: editor.value.isActive('link'), action: openLinkModal },
        { key: 'image', tip: '插入图片 (URL 或本地)', icon: 'M3 5h18v14H3zM8 11a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM21 15l-5-5L5 21', active: false, action: openImageModal },
        { key: 'image-upload', tip: '本地上传图片', icon: 'M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12', active: false, action: triggerFilePicker },
        { key: 'table', tip: '插入表格（自定义行/列）', icon: 'M3 3h18v18H3zM3 9h18M3 15h18M9 3v18M15 3v18', active: editor.value.isActive('table'), action: openTableModal }
      ]
    }
  ]
  return groups
})

// ========== Insert helpers ==========
function openLinkModal() {
  if (!editor.value) return
  const prev = editor.value.getAttributes('link')?.href || ''
  linkUrl.value = prev
  linkText.value = editor.value.state.selection.empty ? '' : (editor.value.getText() || '')
  insertModal.value = 'link'
}
function submitLink() {
  if (!editor.value) return
  const url = linkUrl.value.trim()
  if (!url) { insertModal.value = null; return }
  const text = linkText.value.trim() || url
  if (editor.value.state.selection.empty) {
    editor.value.chain().focus().insertContent(`<a href="${url}">${text}</a>`).run()
  } else {
    editor.value.chain().focus().extendMarkRange('link').setLink({ href: url }).run()
  }
  insertModal.value = null
  linkUrl.value = ''
  linkText.value = ''
}
function unlink() {
  editor.value?.chain().focus().unsetLink().run()
  insertModal.value = null
}
function openImageModal() {
  imageUrl.value = ''
  imageAlt.value = ''
  insertModal.value = 'image'
}
function submitImageUrl() {
  if (!editor.value || !imageUrl.value.trim()) { insertModal.value = null; return }
  editor.value.chain().focus().setImage({ src: imageUrl.value.trim(), alt: imageAlt.value.trim() || '' }).run()
  insertModal.value = null
  imageUrl.value = ''
  imageAlt.value = ''
}
function triggerFilePicker() { fileInputRef.value?.click() }
function onFileChange(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file || !editor.value) return
  const reader = new FileReader()
  reader.onload = () => {
    editor.value?.chain().focus().setImage({ src: String(reader.result), alt: file.name }).run()
  }
  reader.readAsDataURL(file)
  input.value = ''
}

// ========== Table helpers ==========
function openTableModal() {
  // 若已存在表格，提示用户 — 仍允许再次插入
  tableRows.value = 3
  tableCols.value = 3
  tableWithHeader.value = true
  insertModal.value = 'table'
}
function insertTable() {
  if (!editor.value) { insertModal.value = null; return }
  const rows = Math.max(1, Math.min(20, tableRows.value | 0 || 1))
  const cols = Math.max(1, Math.min(10, tableCols.value | 0 || 1))
  const withHeader = !!tableWithHeader.value
  editor.value.chain().focus().insertTable({ rows, cols, withHeaderRow: withHeader }).run()
  insertModal.value = null
}

function newNote() {
  notes.createNote().then(() => message.success('已创建笔记'))
}

const lastSavedLabel = computed(() => {
  if (saveState.value === 'saving') return '保存中…'
  if (saveState.value === 'error') return '保存失败'
  if (!lastSavedAt.value) return ''
  const d = lastSavedAt.value
  const pad = (n: number) => String(n).padStart(2, '0')
  return `已保存 ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
})
</script>

<template>
  <main
    class="h-full flex flex-col bg-[rgb(var(--bg-app))] overflow-hidden transition-[padding] duration-300"
    :class="{ 'pt-0': focusMode }"
  >
    <!-- Editor Toolbar -->
    <div
      v-show="!focusMode"
      class="border-b border-[rgb(var(--border-subtle))] bg-[rgb(var(--bg-surface))]/80 backdrop-blur-md transition-colors"
    >
      <!-- Title row -->
      <div class="px-5 lg:px-8 py-3 flex items-center justify-between gap-3 flex-wrap">
        <div class="min-w-0 flex-1">
          <div class="flex items-center gap-2 mb-0.5">
            <h2 class="font-bold text-[0.95rem] text-[rgb(var(--text-primary))] truncate tracking-tight">
              {{ activeNote?.title || t('notes.empty') }}
            </h2>
            <span
              class="text-[0.65rem] font-mono px-1.5 py-0.5 rounded-md flex items-center gap-1 transition-colors"
              :class="{
                'bg-amber-500/10 text-amber-600 dark:text-amber-400': saveState === 'saving',
                'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400': saveState === 'saved',
                'bg-red-500/10 text-red-600 dark:text-red-400': saveState === 'error',
                'text-[rgb(var(--text-muted))]': saveState === 'idle'
              }"
            >
              <span v-if="saveState === 'saving'" class="w-1.5 h-1.5 rounded-full bg-current animate-pulse"></span>
              <svg v-else-if="saveState === 'saved'" viewBox="0 0 24 24" width="10" height="10" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">
                <path d="M20 6L9 17l-5-5" />
              </svg>
              <svg v-else-if="saveState === 'error'" viewBox="0 0 24 24" width="10" height="10" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round">
                <circle cx="12" cy="12" r="10" />
                <path d="M12 8v4M12 16h.01" />
              </svg>
              <span v-else class="w-1.5 h-1.5 rounded-full bg-current"></span>
              {{ lastSavedLabel || (activeNote ? '实时同步' : '未选中') }}
            </span>
          </div>
          <p class="text-[0.7rem] text-[rgb(var(--text-muted))] mt-0.5">
            {{ t('notes.editorHint') }}
          </p>
        </div>

        <!-- AI Quick Actions -->
        <div class="flex items-center gap-1.5 flex-wrap justify-end">
          <button
            v-for="task in tasks"
            :key="task.key"
            class="btn-modern"
            :class="{ 'btn-primary': selectedTask === task.key && aiLoading }"
            :disabled="aiLoading"
            @click="runAI(task.key)"
          >
            <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path :d="task.icon" />
            </svg>
            {{ t(`ai.${task.key}`) }}
          </button>
        </div>
      </div>

      <!-- Format Toolbar -->
      <div class="px-5 lg:px-8 pb-2.5 flex items-center gap-1 overflow-x-auto custom-scrollbar">
        <template v-for="(group, gi) in tools" :key="group.group">
          <div v-if="gi > 0" class="w-px h-5 bg-[rgb(var(--border-subtle))] mx-1.5 flex-shrink-0"></div>
          <div class="flex items-center gap-0.5 flex-shrink-0">
            <NTooltip v-for="item in group.items" :key="item.key" placement="bottom" :delay="300">
              <template #trigger>
                <button
                  type="button"
                  class="tt-tool"
                  :class="{ 'is-active': item.active, 'is-disabled': item.disabled }"
                  :disabled="item.disabled"
                  @click="item.action"
                >
                  <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path :d="item.icon" />
                  </svg>
                </button>
              </template>
              {{ item.tip }}
            </NTooltip>
          </div>
        </template>

        <div class="flex-1"></div>

        <!-- View controls -->
        <div class="flex items-center gap-0.5 flex-shrink-0">
          <!-- Width switcher -->
          <div class="seg !p-0.5">
            <NTooltip v-for="opt in widthOptions" :key="opt.key" placement="bottom" :delay="300">
              <template #trigger>
                <button
                  type="button"
                  class="seg-btn"
                  :class="{ 'is-active': widthMode === opt.key }"
                  @click="widthMode = opt.key"
                >
                  <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path :d="opt.icon" />
                  </svg>
                </button>
              </template>
              {{ opt.tip }}
            </NTooltip>
          </div>

          <div class="w-px h-5 bg-[rgb(var(--border-subtle))] mx-1.5"></div>

          <NTooltip placement="bottom" :delay="300">
            <template #trigger>
              <button class="tt-tool" @click="showShortcuts = true">
                <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3h6a2 2 0 0 1 2 2v0a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2v0a2 2 0 0 1 2-2zM9 11h6a2 2 0 0 1 2 2v0a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2v0a2 2 0 0 1 2-2zM5 7h0M5 15h0" /></svg>
              </button>
            </template>
            快捷键
          </NTooltip>
        </div>
      </div>
    </div>

    <!-- Focus mode exit -->
    <transition
      enter-active-class="transition-all duration-200 ease-out"
      enter-from-class="opacity-0 -translate-y-2"
      enter-to-class="opacity-100 translate-y-0"
      leave-active-class="transition-all duration-150 ease-in"
      leave-from-class="opacity-100"
      leave-to-class="opacity-0"
    >
      <div
        v-if="focusMode"
        class="absolute top-3 right-3 z-20 flex items-center gap-1.5 px-2.5 py-1.5 rounded-full bg-[rgb(var(--bg-elevated))]/90 border border-[rgb(var(--border-default))] shadow-elev backdrop-blur-md"
      >
        <span class="text-[0.7rem] text-[rgb(var(--text-muted))]">专注模式</span>
        <button
          class="w-5 h-5 rounded-full flex items-center justify-center text-[rgb(var(--text-muted))] hover:bg-[rgb(var(--bg-muted))] hover:text-[rgb(var(--text-primary))] transition-colors"
          @click="focusMode = false"
          title="退出 (Esc)"
        >
          <svg viewBox="0 0 24 24" width="10" height="10" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M18 6L6 18M6 6l12 12" /></svg>
        </button>
      </div>
    </transition>

    <!-- Editor Surface -->
    <div
      class="flex-1 overflow-y-auto custom-scrollbar editor-scroll editor-scroll-flex"
      :class="{ 'pt-10 pb-14': focusMode, 'py-3 sm:py-5': !focusMode }"
    >
      <div
        class="editor-shell mx-auto px-4 sm:px-6 lg:px-8 w-full transition-all duration-300"
        :style="widthClass"
      >
        <article
          class="editor-card animate-fade-in transition-all duration-300"
          :class="{ 'is-full': widthMode === 'full', 'is-focus': focusMode }"
        >
          <EditorContent v-if="editor" :editor="editor" class="tiptap tt-prose editor-content" />
          <NEmpty v-else description="编辑器加载中" />
        </article>
      </div>
    </div>

    <!-- Status Bar -->
    <div
      v-show="!focusMode"
      class="border-t border-[rgb(var(--border-subtle))] bg-[rgb(var(--bg-surface))]/80 backdrop-blur-md px-5 lg:px-8 py-1.5 flex items-center justify-between text-[0.7rem] text-[rgb(var(--text-muted))] font-mono"
    >
      <div class="flex items-center gap-3 flex-wrap">
        <span class="inline-flex items-center gap-1">
          <svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7V4h16v3M9 20h6M12 4v16" /></svg>
          {{ wordCount }} 字
        </span>
        <span class="w-0.5 h-0.5 rounded-full bg-[rgb(var(--border-default))]"></span>
        <span>{{ charCount }} 字符</span>
        <span class="w-0.5 h-0.5 rounded-full bg-[rgb(var(--border-default))]"></span>
        <span>~ {{ readingMinutes }} 分钟阅读</span>
        <span v-if="activeNote" class="hidden sm:inline">
          <span class="w-0.5 h-0.5 rounded-full bg-[rgb(var(--border-default))] mx-2"></span>
          创建于 {{ new Date(activeNote.created_at).toLocaleDateString() }}
        </span>
      </div>
      <div class="flex items-center gap-2">
        <span class="hidden md:inline-flex items-center gap-1 text-[0.65rem]">
          <kbd class="tt-kbd">⌘</kbd><kbd class="tt-kbd">S</kbd>
          <span class="ml-0.5">保存</span>
        </span>
        <span class="hidden md:inline-flex items-center gap-1 text-[0.65rem]">
          <kbd class="tt-kbd">⌘</kbd><kbd class="tt-kbd">⇧</kbd><kbd class="tt-kbd">F</kbd>
          <span class="ml-0.5">专注</span>
        </span>
        <span class="inline-flex items-center gap-1">
          <span class="w-1.5 h-1.5 rounded-full" :class="saveState === 'saved' ? 'bg-emerald-500' : saveState === 'saving' ? 'bg-amber-500 animate-pulse' : saveState === 'error' ? 'bg-red-500' : 'bg-[rgb(var(--text-muted))]'"></span>
          <span>{{ saveState === 'saved' ? '已同步' : saveState === 'saving' ? '同步中' : saveState === 'error' ? '同步失败' : '本地' }}</span>
        </span>
      </div>
    </div>

    <!-- AI Stream Output -->
    <transition
      enter-active-class="transition-all duration-300 ease-out"
      enter-from-class="opacity-0 translate-y-2"
      enter-to-class="opacity-100 translate-y-0"
      leave-active-class="transition-all duration-200 ease-in"
      leave-from-class="opacity-100"
      leave-to-class="opacity-0"
    >
      <div
        v-if="aiOutput || aiLoading"
        class="border-t border-[rgb(var(--border-subtle))] bg-[rgb(var(--bg-surface))] p-4"
      >
        <div class="flex items-center justify-between mb-2.5">
          <div class="flex items-center gap-2">
            <span class="brand-mark !w-6 !h-6 !text-[0.7rem] !rounded-md">AI</span>
            <span class="text-[0.7rem] text-[rgb(var(--text-secondary))] font-mono">
              {{ aiMeta.provider || 'router' }} · {{ aiMeta.reason || selectedTask }}
            </span>
            <span v-if="aiLoading" class="typing-dots text-[rgb(var(--brand-500))]">
              <span></span><span></span><span></span>
            </span>
          </div>
          <div class="flex items-center gap-1">
            <NButton size="tiny" quaternary class="!rounded-lg" @click="aiOutput = ''; aiLoading = false">
              关闭
            </NButton>
            <NButton size="tiny" type="primary" class="!rounded-lg" @click="applyAIOutput">
              <span class="inline-flex items-center gap-1">
                <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M5 13l4 4L19 7"/>
                </svg>
                应用结果
              </span>
            </NButton>
          </div>
        </div>
        <div
          class="ai-output text-[0.825rem] ai-bubble max-h-48 overflow-auto custom-scrollbar"
          :class="{ 'is-streaming': aiLoading }"
        >{{ aiOutput }}</div>
      </div>
    </transition>

    <!-- Shortcuts Modal -->
    <transition
      enter-active-class="transition-all duration-200 ease-out"
      enter-from-class="opacity-0"
      enter-to-class="opacity-100"
      leave-active-class="transition-all duration-150 ease-in"
      leave-from-class="opacity-100"
      leave-to-class="opacity-0"
    >
      <div
        v-if="showShortcuts"
        class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm"
        @click.self="showShortcuts = false"
      >
        <div class="surface-elev max-w-md w-full p-6 shadow-pop animate-scale-in">
          <div class="flex items-center justify-between mb-5">
            <h3 class="font-bold text-base">快捷键</h3>
            <button
              class="w-7 h-7 rounded-lg flex items-center justify-center text-[rgb(var(--text-muted))] hover:bg-[rgb(var(--bg-muted))] hover:text-[rgb(var(--text-primary))]"
              @click="showShortcuts = false"
            >
              <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M18 6L6 18M6 6l12 12" /></svg>
            </button>
          </div>
          <div class="space-y-2.5">
            <div v-for="sc in [
              { k: ['⌘', 'B'], d: '加粗' },
              { k: ['⌘', 'I'], d: '斜体' },
              { k: ['⌘', 'Z'], d: '撤销' },
              { k: ['⌘', '⇧', 'Z'], d: '重做' },
              { k: ['⌘', 'S'], d: '手动保存' },
              { k: ['⌘', '⇧', 'F'], d: '专注模式' },
              { k: ['Esc'], d: '退出专注' }
            ]" :key="sc.d" class="flex items-center justify-between py-1.5">
              <span class="text-[0.82rem] text-[rgb(var(--text-secondary))]">{{ sc.d }}</span>
              <span class="flex items-center gap-1">
                <kbd v-for="(key, i) in sc.k" :key="i" class="tt-kbd">{{ key }}</kbd>
              </span>
            </div>
          </div>
        </div>
      </div>
    </transition>

    <!-- 隐藏的文件选择器（用于本地上传图片） -->
    <input
      ref="fileInputRef"
      type="file"
      accept="image/*"
      class="hidden"
      @change="onFileChange"
    />

    <!-- 链接弹窗 -->
    <NModal
      :show="insertModal === 'link'"
      preset="card"
      style="max-width: 460px"
      title="插入 / 编辑链接"
      :bordered="false"
      :mask-closable="true"
      @update:show="(v: boolean) => { if (!v) insertModal = null }"
    >
      <div class="space-y-3">
        <div>
          <label class="text-xs text-[rgb(var(--text-muted))] font-medium">链接地址</label>
          <NInput v-model:value="linkUrl" placeholder="https://example.com" />
        </div>
        <div>
          <label class="text-xs text-[rgb(var(--text-muted))] font-medium">显示文字（可选）</label>
          <NInput v-model:value="linkText" placeholder="留空则使用 URL" />
        </div>
        <div class="flex justify-end gap-2 pt-1">
          <NButton v-if="editor?.isActive('link')" size="small" @click="unlink">移除链接</NButton>
          <NButton size="small" @click="insertModal = null">取消</NButton>
          <NButton size="small" type="primary" @click="submitLink">确认</NButton>
        </div>
      </div>
    </NModal>

    <!-- 图片弹窗 -->
    <NModal
      :show="insertModal === 'image'"
      preset="card"
      style="max-width: 460px"
      title="插入图片"
      :bordered="false"
      :mask-closable="true"
      @update:show="(v: boolean) => { if (!v) insertModal = null }"
    >
      <div class="space-y-3">
        <div>
          <label class="text-xs text-[rgb(var(--text-muted))] font-medium">图片地址（URL）</label>
          <NInput v-model:value="imageUrl" placeholder="https://..." />
        </div>
        <div>
          <label class="text-xs text-[rgb(var(--text-muted))] font-medium">描述（alt 文本）</label>
          <NInput v-model:value="imageAlt" placeholder="可选，辅助阅读器识别" />
        </div>
        <div class="flex justify-end gap-2 pt-1">
          <NButton size="small" @click="insertModal = null">取消</NButton>
          <NButton size="small" type="primary" @click="submitImageUrl">确认</NButton>
        </div>
      </div>
    </NModal>

    <!-- 表格弹窗 -->
    <NModal
      :show="insertModal === 'table'"
      preset="card"
      style="max-width: 480px"
      title="插入表格"
      :bordered="false"
      :mask-closable="true"
      @update:show="(v: boolean) => { if (!v) insertModal = null }"
    >
      <div class="space-y-4">
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="text-xs text-[rgb(var(--text-muted))] font-medium">行数</label>
            <NInputNumber
              v-model:value="tableRows"
              :min="1"
              :max="20"
              :step="1"
              size="small"
              button-placement="both"
              class="w-full"
            />
          </div>
          <div>
            <label class="text-xs text-[rgb(var(--text-muted))] font-medium">列数</label>
            <NInputNumber
              v-model:value="tableCols"
              :min="1"
              :max="10"
              :step="1"
              size="small"
              button-placement="both"
              class="w-full"
            />
          </div>
        </div>

        <div>
          <label class="text-xs text-[rgb(var(--text-muted))] font-medium">表头类型</label>
          <div class="mt-1.5 grid grid-cols-2 gap-2">
            <button
              type="button"
              class="table-type"
              :class="{ 'is-active': tableWithHeader }"
              @click="tableWithHeader = true"
            >
              <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
                <rect x="3" y="4" width="18" height="16" rx="1.5"/>
                <path d="M3 9h18"/>
                <path d="M3 14h18M9 14v6M15 14v6" opacity="0.45"/>
              </svg>
              <div class="flex flex-col items-start">
                <span class="text-[0.78rem] font-semibold">带表头</span>
                <span class="text-[0.62rem] text-[rgb(var(--text-muted))]">首行加粗背景</span>
              </div>
            </button>
            <button
              type="button"
              class="table-type"
              :class="{ 'is-active': !tableWithHeader }"
              @click="tableWithHeader = false"
            >
              <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
                <rect x="3" y="4" width="18" height="16" rx="1.5"/>
                <path d="M3 9h18M3 14h18M3 19h18" opacity="0.45"/>
                <path d="M9 4v15M15 4v15" opacity="0.45"/>
              </svg>
              <div class="flex flex-col items-start">
                <span class="text-[0.78rem] font-semibold">不带表头</span>
                <span class="text-[0.62rem] text-[rgb(var(--text-muted))]">纯数据网格</span>
              </div>
            </button>
          </div>
        </div>

        <!-- 实时预览 -->
        <div class="rounded-lg border border-[rgb(var(--border-subtle))] bg-[rgb(var(--bg-muted))] p-2.5 overflow-auto">
          <div class="text-[0.6rem] font-mono text-[rgb(var(--text-muted))] mb-1.5 uppercase tracking-wider">预览</div>
          <table class="w-full text-[0.65rem] border-collapse">
            <tr v-if="tableWithHeader">
              <th v-for="c in Math.min(tableCols, 6)" :key="'h' + c" class="px-1.5 py-1 border border-[rgb(var(--border-subtle))] bg-[rgb(var(--bg-elevated))] font-semibold">表头 {{ c }}</th>
            </tr>
            <tr v-for="r in Math.min(tableRows, 5)" :key="'r' + r">
              <td v-for="c in Math.min(tableCols, 6)" :key="'c' + c" class="px-1.5 py-1 border border-[rgb(var(--border-subtle))]">单元 {{ r }}.{{ c }}</td>
            </tr>
            <tr v-if="tableRows > 5 || tableCols > 6">
              <td :colspan="Math.min(tableCols, 6)" class="text-center text-[rgb(var(--text-muted))] py-0.5 text-[0.58rem]">… 更多单元格</td>
            </tr>
          </table>
        </div>

        <div class="flex justify-end gap-2 pt-1">
          <NButton size="small" @click="insertModal = null">取消</NButton>
          <NButton size="small" type="primary" @click="insertTable">确认插入</NButton>
        </div>
      </div>
    </NModal>
  </main>
</template>
