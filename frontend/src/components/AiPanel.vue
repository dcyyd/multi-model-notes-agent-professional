<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import RagChat from './RagChat.vue'
const { t } = useI18n()
</script>

<template>
  <aside class="ai-pane h-full flex flex-col bg-[rgb(var(--bg-surface))]">
    <header class="ai-header">
      <div class="ai-brand">
        <span class="brand-mark">AI</span>
        <div class="ai-brand-text">
          <h2 class="ai-title">{{ t('ai.panel') }}</h2>
          <p class="ai-sub">SSE · ModelRouter · Hybrid RAG</p>
        </div>
      </div>
    </header>
    <div class="ai-body">
      <RagChat />
    </div>
  </aside>
</template>

<style scoped>
.ai-header {
  padding: 0.55rem 0.8rem 0.5rem;
  border-bottom: 1px solid rgb(var(--border-subtle));
  flex-shrink: 0;
  background: linear-gradient(180deg, rgb(var(--bg-muted) / 0.4), transparent);
}

.ai-brand {
  display: flex;
  align-items: center;
  gap: 0.55rem;
}

.ai-brand :deep(.brand-mark) {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  font-size: 0.68rem;
  box-shadow: 0 2px 8px -2px rgb(var(--brand-500) / 0.5);
}

.ai-brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.1;
}

.ai-title {
  font-size: 0.82rem;
  font-weight: 700;
  letter-spacing: -0.005em;
  color: rgb(var(--text-primary));
}

.ai-sub {
  font-size: 0.56rem;
  font-family: 'SF Mono', 'JetBrains Mono', monospace;
  color: rgb(var(--text-muted));
  margin-top: 2px;
  letter-spacing: 0.02em;
}

.ai-body {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}
</style>
