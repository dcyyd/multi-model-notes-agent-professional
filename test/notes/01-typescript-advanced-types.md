# TypeScript 高级类型完全指南

> **标签**：#TypeScript #类型系统 #前端开发
> **创建时间**：2026-06-12
> **最后更新**：2026-06-12

## 一、概述

TypeScript 的类型系统是其最强大的特性之一。除了基础的 `string`、`number`、`boolean` 之外，它还提供了一系列高级类型工具，能够在编译期捕获更多错误，提升代码可维护性。本文系统梳理 TypeScript 高级类型，覆盖类型操作符、条件类型、映射类型、模板字面量类型等核心概念。

## 二、联合类型与交叉类型

### 2.1 联合类型（Union Types）

联合类型表示一个值可以是多种类型之一，使用 `|` 分隔。

```typescript
type Status = 'pending' | 'success' | 'error'

function handleStatus(status: Status) {
  if (status === 'success') {
    // 此处 status 被自动收窄为 'success'
    console.log('操作成功')
  }
}
```

**关键要点**：
- 联合类型在条件分支中会被自动收窄（type narrowing）
- 字面量联合类型常用于枚举场景，比 TS enum 更轻量

### 2.2 交叉类型（Intersection Types）

交叉类型将多个类型合并为一个，必须满足所有类型。

```typescript
type User = { name: string; age: number }
type Admin = User & { role: 'admin'; permissions: string[] }

const admin: Admin = {
  name: 'Alice',
  age: 30,
  role: 'admin',
  permissions: ['read', 'write']
}
```

## 三、泛型（Generics）

### 3.1 基础泛型

泛型允许在定义函数、接口、类时不预先指定具体类型，而是使用时再指定。

```typescript
function identity<T>(arg: T): T {
  return arg
}

const result1 = identity<string>('hello')
const result2 = identity<number>(42)
```

### 3.2 泛型约束

通过 `extends` 关键字约束泛型必须满足的条件。

```typescript
interface HasLength { length: number }

function logLength<T extends HasLength>(arg: T): void {
  console.log(arg.length)
}

logLength('hello')  // 5
logLength([1, 2, 3])  // 3
logLength(42)  // ❌ 编译错误：number 没有 length 属性
```

## 四、条件类型（Conditional Types）

条件类型形如 `T extends U ? X : Y`，根据类型关系选择分支。

```typescript
type IsString<T> = T extends string ? true : false

type A = IsString<string>  // true
type B = IsString<number>  // false
```

### 4.1 `infer` 关键字

`infer` 用于在条件类型中提取类型信息，是 TypeScript 类型体操的核心。

```typescript
type ReturnType<T> = T extends (...args: any[]) => infer R ? R : never

function foo() { return 42 }
type FooReturn = ReturnType<typeof foo>  // number
```

```typescript
type PromiseType<T> = T extends Promise<infer U> ? U : T

type A = PromiseType<Promise<string>>  // string
type B = PromiseType<number>          // number
```

## 五、映射类型（Mapped Types）

映射类型基于已有类型创建新类型，通过 `in` 关键字遍历键。

### 5.1 基础映射

```typescript
type Readonly<T> = {
  readonly [K in keyof T]: T[K]
}

interface User { name: string; age: number }
type ReadonlyUser = Readonly<User>
// 等价于 { readonly name: string; readonly age: number }
```

### 5.2 修饰符控制

- `+readonly` / `-readonly`：添加/移除只读
- `+?` / `-?`：添加/移除可选

```typescript
type Mutable<T> = {
  -readonly [K in keyof T]: T[K]
}
```

## 六、模板字面量类型（Template Literal Types）

TypeScript 4.1 引入的特性，支持字符串字面量类型的拼接。

```typescript
type EventName<T extends string> = `on${Capitalize<T>}`

type MouseEvents = EventName<'click' | 'mouseover'>
// 'onClick' | 'onMouseover'
```

## 七、工具类型实战

TypeScript 内置的实用工具类型：

| 工具类型 | 作用 | 示例 |
|---------|------|------|
| `Partial<T>` | 所有属性变为可选 | `Partial<User>` |
| `Required<T>` | 所有属性变为必填 | `Required<User>` |
| `Readonly<T>` | 所有属性变为只读 | `Readonly<User>` |
| `Pick<T, K>` | 选取部分属性 | `Pick<User, 'name'>` |
| `Omit<T, K>` | 排除部分属性 | `Omit<User, 'age'>` |
| `Record<K, V>` | 创建键值对类型 | `Record<string, number>` |
| `Exclude<T, U>` | 从 T 中排除 U | `Exclude<'a'\|'b', 'a'>` |
| `Extract<T, U>` | 从 T 中提取 U | `Extract<'a'\|'b', 'a'>` |
| `NonNullable<T>` | 排除 null 和 undefined | `NonNullable<string\|null>` |

## 八、案例：API 响应类型设计

下面是一个综合案例，演示如何利用高级类型设计健壮的 API 响应类型。

```typescript
// 基础响应结构
interface ApiResponse<T> {
  code: number
  message: string
  data: T
}

// 列表响应（带分页）
interface Paginated<T> {
  items: T[]
  total: number
  page: number
  pageSize: number
}

// 错误类型
type ApiError = {
  code: number
  message: string
  details?: Record<string, string>
}

// 用户类型
interface User {
  id: string
  name: string
  email: string
  avatar?: string
}

// 派生类型
type UserListResponse = ApiResponse<Paginated<User>>
type UserDetailResponse = ApiResponse<User>
type CreateUserPayload = Omit<User, 'id'>

// 客户端封装（自动解包 data）
async function request<T>(url: string): Promise<T> {
  const res = await fetch(url)
  const json: ApiResponse<T> = await res.json()
  if (json.code !== 0) throw new Error(json.message)
  return json.data
}

// 使用
const users = await request<UserListResponse>('/api/users')
// users.data.items → User[]
```

## 九、关键要点总结

1. **优先使用字面量联合类型代替 enum**，更轻量、tree-shaking 友好
2. **泛型是编写可复用代码的核心**，配合 `extends` 约束保证类型安全
3. **`infer` 是类型推导的瑞士军刀**，能实现 `ReturnType`、`Parameters` 等高级推导
4. **映射类型可以批量转换类型属性**，避免重复定义相似结构
5. **模板字面量类型让字符串操作可类型化**，特别适合事件名、路由名等场景

## 十、参考资料

- TypeScript 官方文档：[handbook/2/types-from-types](https://www.typescriptlang.org/docs/handbook/2/types-from-types.html)
- Type Challenges 练习库：<https://github.com/type-challenges/type-challenges>
- 《Programming TypeScript》中文版（O'Reilly）

## 附录：常见类型体操模式

### 深度 Readonly
```typescript
type DeepReadonly<T> = {
  readonly [K in keyof T]: T[K] extends object ? DeepReadonly<T[K]> : T[K]
}
```

### 深度 Partial
```typescript
type DeepPartial<T> = {
  [K in keyof T]?: T[K] extends object ? DeepPartial<T[K]> : T[K]
}
```

### 函数参数提取
```typescript
type Parameters<T extends (...args: any) => any> =
  T extends (...args: infer P) => any ? P : never
```
