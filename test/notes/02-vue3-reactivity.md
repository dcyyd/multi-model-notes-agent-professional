# Vue 3 响应式系统原理解析

> **标签**：#Vue3 #响应式 #前端框架 #Proxy
> **创建时间**：2026-06-12

## 一、为什么需要响应式系统

在现代前端开发中，UI 与状态的同步是核心挑战。Vue 的响应式系统让开发者**只关注状态本身**，无需手动操作 DOM 即可让视图自动更新。

## 二、Vue 2 vs Vue 3 响应式实现对比

| 维度 | Vue 2 | Vue 3 |
|------|-------|-------|
| 实现机制 | `Object.defineProperty` | `Proxy` |
| 数组支持 | 需要特殊处理 | 原生支持 |
| 新增/删除属性 | 需 `Vue.set`/`Vue.delete` | 自动追踪 |
| Map/Set/WeakMap | 不支持 | 支持 |
| 性能 | 递归遍历所有属性 | 懒代理 |
| 嵌套对象 | 初始化时递归 | 访问时懒代理 |

## 三、核心 API：`reactive` 与 `ref`

### 3.1 `reactive`

`reactive` 用于将**对象**转为响应式对象（基于 Proxy）。

```typescript
import { reactive } from 'vue'

const state = reactive({
  count: 0,
  user: { name: 'Alice' }
})

state.count++          // 触发更新
state.user.name = 'Bob'  // 嵌套属性也响应
```

### 3.2 `ref`

`ref` 用于将**基本类型**或**对象**包装为响应式引用，通过 `.value` 访问。

```typescript
import { ref } from 'vue'

const count = ref(0)
console.log(count.value)  // 0
count.value++             // 触发更新

// 在模板中自动解包：{{ count }}（不需要 .value）
```

### 3.3 何时用哪个？

- **基本类型**（number/string/boolean）→ `ref`
- **对象/数组** → `reactive` 或 `ref(对象)`（习惯上对象用 reactive）
- **统一性考虑** → 全部用 `ref`（组合式 API 推荐风格）

## 四、底层实现：Proxy + Reflect

### 4.1 Proxy 基础

```typescript
const target = { count: 0 }
const handler = {
  get(target, key, receiver) {
    console.log(`GET ${String(key)}`)
    return Reflect.get(target, key, receiver)
  },
  set(target, key, value, receiver) {
    console.log(`SET ${String(key)} = ${value}`)
    return Reflect.set(target, key, value, receiver)
  }
}

const proxy = new Proxy(target, handler)
proxy.count         // GET count
proxy.count = 1     // SET count = 1
```

### 4.2 简易响应式实现

```typescript
// 依赖收集容器（WeakMap: target → Map: key → effect[]）
const depMap = new WeakMap<object, Map<string, Set<Function>>>()

let activeEffect: Function | null = null

function track(target: object, key: string) {
  if (!activeEffect) return
  let deps = depMap.get(target)
  if (!deps) { deps = new Map(); depMap.set(target, deps) }
  let effects = deps.get(key)
  if (!effects) { effects = new Set(); deps.set(key, effects) }
  effects.add(activeEffect)
}

function trigger(target: object, key: string) {
  const deps = depMap.get(target)
  if (!deps) return
  const effects = deps.get(key)
  effects?.forEach(fn => fn())
}

function reactive<T extends object>(target: T): T {
  return new Proxy(target, {
    get(t, k, r) { track(t, k as string); return Reflect.get(t, k, r) },
    set(t, k, v, r) { const ok = Reflect.set(t, k, v, r); trigger(t, k as string); return ok }
  })
}

// effect 函数：注册副作用
function effect(fn: Function) {
  activeEffect = fn
  fn()  // 立即执行，触发 track
  activeEffect = null
}
```

## 五、计算属性：`computed`

计算属性是基于响应式数据的**派生值**，具有缓存特性。

```typescript
import { ref, computed } from 'vue'

const count = ref(1)
const doubled = computed(() => count.value * 2)

console.log(doubled.value)  // 2
count.value = 2
console.log(doubled.value)  // 4（自动更新）
```

**内部机制**：
- 第一次访问 `.value` 时执行 getter，结果缓存
- 内部维护一个 `dirty` 标志，依赖变化时置为 true
- 下次访问发现 dirty 重新计算

## 六、侦听器：`watch` vs `watchEffect`

### 6.1 `watch`：精确监听特定源

```typescript
import { ref, watch } from 'vue'

const count = ref(0)

// 监听 ref
watch(count, (newVal, oldVal) => {
  console.log(`count: ${oldVal} → ${newVal}`)
})

// 监听多个源
watch([count, name], ([newCount, newName]) => { /* ... */ })

// 监听对象属性（需要 deep）
watch(state, () => { /* ... */ }, { deep: true })
```

### 6.2 `watchEffect`：自动收集依赖

```typescript
import { watchEffect } from 'vue'

watchEffect(() => {
  console.log(`count is ${count.value}`)  // 自动追踪 count
})
```

## 七、生命周期钩子（组合式 API）

| 选项式 API | 组合式 API | 触发时机 |
|-----------|-----------|----------|
| `beforeCreate` | 无（setup 等价） | 组件实例创建前 |
| `created` | 无（setup 等价） | 组件实例创建后 |
| `beforeMount` | `onBeforeMount` | 挂载前 |
| `mounted` | `onMounted` | 挂载后 |
| `beforeUpdate` | `onBeforeUpdate` | 更新前 |
| `updated` | `onUpdated` | 更新后 |
| `beforeUnmount` | `onBeforeUnmount` | 卸载前 |
| `unmounted` | `onUnmounted` | 卸载后 |

## 八、案例：Todo 应用核心逻辑

```vue
<script setup lang="ts">
import { ref, computed, watch } from 'vue'

interface Todo { id: number; text: string; done: boolean }

const todos = ref<Todo[]>([])
const filter = ref<'all' | 'active' | 'done'>('all')
const input = ref('')

const visibleTodos = computed(() => {
  if (filter.value === 'active') return todos.value.filter(t => !t.done)
  if (filter.value === 'done') return todos.value.filter(t => t.done)
  return todos.value
})

function addTodo() {
  if (!input.value.trim()) return
  todos.value.push({ id: Date.now(), text: input.value, done: false })
  input.value = ''
}

// 自动持久化
watch(todos, (val) => {
  localStorage.setItem('todos', JSON.stringify(val))
}, { deep: true })
</script>

<template>
  <input v-model="input" @keyup.enter="addTodo" />
  <ul>
    <li v-for="t in visibleTodos" :key="t.id">
      <input type="checkbox" v-model="t.done" />
      <span :class="{ done: t.done }">{{ t.text }}</span>
    </li>
  </ul>
</template>
```

## 九、关键要点总结

1. **Vue 3 用 Proxy 替代 Object.defineProperty**，从根源解决 Vue 2 响应式缺陷
2. **`ref` 适合基本类型，`reactive` 适合对象**，但风格上可统一用 `ref`
3. **计算属性有缓存**，依赖不变不会重新计算
4. **`watchEffect` 自动收集依赖**，适合副作用场景；`watch` 更精确
5. **组合式 API 让逻辑复用更容易**（自定义 composable）

## 十、参考资料

- Vue 3 官方文档：<https://cn.vuejs.org/guide/introduction.html>
- Vue 3 源码仓库：<https://github.com/vuejs/core>
- 《Vue.js 设计与实现》霍春阳著
