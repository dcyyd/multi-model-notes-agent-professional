<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { NUpload, NButton, NTag, useMessage, NIcon, NSpin } from 'naive-ui'
import { uploadForm, request } from '../api/http'
import type { KnowledgeDocument } from '../api/types'
import { formatBytes } from '../utils/format'

const emit = defineEmits<{ uploaded: [] }>()
const message = useMessage()
const docs = ref<KnowledgeDocument[]>([])
const loading = ref(false)
const isCollapsed = ref(true) // 默认折叠，节省左侧栏空间

async function refresh() {
  docs.value = await request<KnowledgeDocument[]>('/api/documents')
}

async function handleUpload(options: any) {
  loading.value = true
  try {
    const form = new FormData()
    form.append('file', options.file.file as File)
    await uploadForm<KnowledgeDocument>('/api/documents/upload', form)
    message.success('上传成功，后台解析入库中')
    options.onFinish()
    await refresh()
    emit('uploaded')
  } catch (error: any) {
    message.error(error.message || '上传失败')
    options.onError()
  } finally {
    loading.value = false
  }
}

const statusTone = (status: string) => {
  if (status === 'ready') return 'success'
  if (status === 'failed' || status === 'error') return 'error'
  if (status === 'processing' || status === 'pending') return 'info'
  return 'default'
}

const statusLabel = (status: string) => {
  const map: Record<string, string> = {
    ready: '就绪',
    processing: '处理中',
    pending: '等待',
    failed: '失败',
    error: '异常'
  }
  return map[status] || status
}

onMounted(refresh)
</script>

<template>
  <div class="border-t border-[rgb(var(--border-subtle))] bg-[rgb(var(--bg-app))] transition-colors">
    <!-- Header -->
    <div class="px-4 py-3 flex items-center justify-between">
      <div class="flex items-center gap-2 min-w-0">
        <div class="w-7 h-7 rounded-lg bg-gradient-to-br from-brand-500/15 to-violet-500/15 flex items-center justify-center text-brand-600 dark:text-brand-300 flex-shrink-0">
          <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" />
            <path d="M14 2v6h6M16 13H8M16 17H8M10 9H8" />
          </svg>
        </div>
        <div class="min-w-0">
          <p class="font-semibold text-[0.8rem] text-[rgb(var(--text-primary))] tracking-tight">知识库</p>
          <p class="text-[0.65rem] text-[rgb(var(--text-muted))] mt-0.5">{{ docs.length }} 份文档</p>
        </div>
      </div>
      <button
        type="button"
        class="w-6 h-6 rounded-md flex items-center justify-center text-[rgb(var(--text-muted))] hover:bg-[rgb(var(--bg-muted))] hover:text-[rgb(var(--text-primary))] transition-colors"
        :title="isCollapsed ? '展开' : '折叠'"
        @click="isCollapsed = !isCollapsed"
      >
        <svg
          viewBox="0 0 24 24"
          width="12"
          height="12"
          fill="none"
          stroke="currentColor"
          stroke-width="2.5"
          stroke-linecap="round"
          stroke-linejoin="round"
          :class="['transition-transform duration-200', isCollapsed ? '-rotate-90' : 'rotate-0']"
        >
          <path d="M6 9l6 6 6-6" />
        </svg>
      </button>
    </div>

    <div v-show="!isCollapsed" class="px-3 pb-3 space-y-2.5">
      <NUpload
        :custom-request="handleUpload"
        :show-file-list="false"
        accept=".pdf,.doc,.docx,.md,.markdown,.txt"
      >
        <NButton
          block
          :loading="loading"
          class="!h-9 !rounded-xl !font-semibold !border-dashed !border-[rgb(var(--border-default))] hover:!border-brand-500 hover:!bg-brand-500/5 !text-[rgb(var(--text-secondary))] hover:!text-brand-600 dark:hover:!text-brand-300 transition-all"
        >
          <span class="inline-flex items-center gap-1.5">
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M17 8l-5-5-5 5M12 3v12" />
            </svg>
            上传知识文档
          </span>
        </NButton>
      </NUpload>

      <div v-if="docs.length" class="space-y-1.5 max-h-48 overflow-y-auto custom-scrollbar pr-0.5">
        <div
          v-for="doc in docs"
          :key="doc.id"
          class="group relative px-2.5 py-2 rounded-lg border border-[rgb(var(--border-subtle))] bg-[rgb(var(--bg-surface))] hover:border-brand-500/40 hover:shadow-soft transition-all"
        >
          <div class="flex items-start justify-between gap-2">
            <p class="text-[0.75rem] font-medium text-[rgb(var(--text-primary))] truncate flex-1" :title="doc.filename">
              {{ doc.filename }}
            </p>
            <NTag
              :type="statusTone(doc.status) as any"
              size="small"
              round
              class="!text-[0.6rem] !h-4 !px-1.5"
            >
              <NSpin v-if="doc.status === 'processing'" :size="8" class="mr-1" />
              {{ statusLabel(doc.status) }}
            </NTag>
          </div>
          <div class="flex items-center gap-2 mt-1 text-[0.65rem] text-[rgb(var(--text-muted))] font-mono">
            <span>{{ doc.chunk_count }} chunks</span>
            <span class="w-0.5 h-0.5 rounded-full bg-[rgb(var(--border-default))]"></span>
            <span>{{ formatBytes(doc.file_size) }}</span>
          </div>
          <div
            v-if="doc.error"
            class="mt-1.5 text-[0.65rem] text-red-500 dark:text-red-400 line-clamp-2 leading-snug"
          >
            {{ doc.error }}
          </div>
        </div>
      </div>

      <div v-else class="text-center py-3 text-[0.7rem] text-[rgb(var(--text-muted))]">
        暂无文档
      </div>
    </div>
  </div>
</template>
