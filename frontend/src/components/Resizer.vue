<script setup lang="ts">
import { ref, onBeforeUnmount, computed } from 'vue'

interface Props {
  side?: 'left' | 'right'
  min?: number
  max?: number
  modelValue: number
  collapsed?: boolean
  storageKey?: string
}

const props = withDefaults(defineProps<Props>(), {
  side: 'right',
  min: 220,
  max: 720,
  collapsed: false,
  storageKey: ''
})

const emit = defineEmits<{
  (e: 'update:modelValue', value: number): void
  (e: 'update:collapsed', value: boolean): void
}>()

const STORAGE_PREFIX = 'workspace-resizer:'

function writeStored(width: number, collapsed: boolean) {
  if (!props.storageKey || typeof window === 'undefined') return
  try {
    localStorage.setItem(
      STORAGE_PREFIX + props.storageKey,
      JSON.stringify({ width, collapsed })
    )
  } catch { /* ignore */ }
}

const dragging = ref(false)
let startX = 0
let startWidth = 0

function onPointerDown(e: PointerEvent) {
  if (props.collapsed) return
  dragging.value = true
  startX = e.clientX
  startWidth = props.modelValue
  ;(e.target as HTMLElement).setPointerCapture?.(e.pointerId)
  document.body.style.userSelect = 'none'
  document.body.style.cursor = 'col-resize'
  window.addEventListener('pointermove', onPointerMove)
  window.addEventListener('pointerup', onPointerUp, { once: true })
}

function onPointerMove(e: PointerEvent) {
  if (!dragging.value) return
  const delta = props.side === 'right' ? e.clientX - startX : startX - e.clientX
  const next = Math.max(props.min, Math.min(props.max, startWidth + delta))
  emit('update:modelValue', next)
}

function onPointerUp() {
  if (!dragging.value) return
  dragging.value = false
  document.body.style.userSelect = ''
  document.body.style.cursor = ''
  window.removeEventListener('pointermove', onPointerMove)
  if (props.storageKey) writeStored(props.modelValue, props.collapsed)
}

function toggleCollapsed() {
  const next = !props.collapsed
  emit('update:collapsed', next)
  if (props.storageKey) writeStored(props.modelValue, next)
}

function onDoubleClick() {
  if (props.collapsed) return
  toggleCollapsed()
}

onBeforeUnmount(() => {
  window.removeEventListener('pointermove', onPointerMove)
  document.body.style.userSelect = ''
  document.body.style.cursor = ''
})

const handleStyle = computed(() => ({
  [props.side === 'right' ? 'right' : 'left']: '0',
  cursor: props.collapsed ? 'default' : 'col-resize',
  pointerEvents: props.collapsed ? 'none' : 'auto'
}))
</script>

<template>
  <!--
    折叠态下整组件不渲染（无展开入口；顶栏按钮是唯一开关）
    展开态下显示 6px 拖拽手柄 + 悬浮出现的内嵌折叠按钮
  -->
  <div
    v-if="!collapsed"
    class="resizer-handle"
    :class="[side === 'right' ? 'is-right' : 'is-left', { 'is-dragging': dragging }]"
    :style="handleStyle"
    @pointerdown="onPointerDown"
    @dblclick="onDoubleClick"
  >
    <!-- Drag bar - the colored vertical line on hover -->
    <span class="resizer-bar" aria-hidden="true"></span>
    <span class="resizer-grip" aria-hidden="true"></span>

    <!-- In-pane collapse button (visible on hover, secondary affordance) -->
    <button
      type="button"
      class="resizer-close"
      :title="side === 'right' ? '收起面板' : '收起侧栏'"
      :aria-label="side === 'right' ? '收起 AI 面板' : '收起侧栏'"
      @click.stop="toggleCollapsed"
      @pointerdown.stop
    >
      <svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
        <path v-if="side === 'right'" d="M9 6l6 6-6 6" />
        <path v-else d="M15 6l-6 6 6 6" />
      </svg>
    </button>
  </div>
</template>

<style scoped>
.resizer-handle {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 6px;
  z-index: 25;
  display: flex;
  align-items: center;
  justify-content: center;
  user-select: none;
  touch-action: none;
}

.resizer-handle.is-right { right: 0; }
.resizer-handle.is-left { left: 0; }

/* Drag bar - the colored vertical line on hover */
.resizer-bar {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 50%;
  width: 1px;
  transform: translateX(-50%);
  background: transparent;
  transition: background 0.2s var(--ease-out);
}

.resizer-handle:hover .resizer-bar,
.resizer-handle.is-dragging .resizer-bar {
  background: linear-gradient(
    180deg,
    transparent 0%,
    rgb(var(--brand-500) / 0.5) 20%,
    rgb(var(--brand-500) / 0.5) 80%,
    transparent 100%
  );
}

/* Grip dots - subtle vertical pill on hover */
.resizer-grip {
  position: relative;
  width: 3px;
  height: 38px;
  border-radius: 999px;
  background: rgb(var(--border-default));
  opacity: 0;
  transition: opacity 0.2s var(--ease-out), background 0.2s var(--ease-out);
  flex-shrink: 0;
  z-index: 2;
}

.resizer-handle:hover .resizer-grip,
.resizer-handle.is-dragging .resizer-grip {
  opacity: 1;
  background: rgb(var(--brand-500));
}

/* In-pane collapse button - appears on hover inside the panel */
.resizer-close {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  width: 18px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgb(var(--bg-elevated));
  border: 1px solid rgb(var(--border-default));
  border-radius: 6px;
  color: rgb(var(--text-secondary));
  cursor: pointer;
  opacity: 0;
  transition: all 0.2s var(--ease-out);
  z-index: 3;
  box-shadow: var(--shadow-soft);
  padding: 0;
}

.resizer-handle:hover .resizer-close,
.resizer-close:focus-visible {
  opacity: 1;
}

.resizer-close:hover {
  color: rgb(var(--brand-600));
  border-color: rgb(var(--brand-500) / 0.4);
  background: rgb(var(--bg-elevated));
  transform: translateY(-50%) scale(1.05);
}

.resizer-handle.is-right .resizer-close { right: -9px; }
.resizer-handle.is-left .resizer-close { left: -9px; }
</style>
