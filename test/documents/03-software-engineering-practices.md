# 软件工程实践手册

**文档编号**：DOC-2026-003
**版本**：v1.0
**发布日期**：2026-06-12
**文档类型**：技术规范
**适用范围**：软件研发团队

---

## 目录

1. [引言](#1-引言)
2. [编码规范](#2-编码规范)
3. [版本控制](#3-版本控制)
4. [代码审查](#4-代码审查)
5. [测试策略](#5-测试策略)
6. [持续集成与部署](#6-持续集成与部署)
7. [可观测性](#7-可观测性)
8. [安全开发](#8-安全开发)
9. [故障复盘](#9-故障复盘)
10. [参考资料](#10-参考资料)

---

## 1. 引言

软件工程是系统化、规范化的软件开发方法学。本手册总结本团队在长期实践中形成的工程规范，涵盖编码、版本控制、测试、部署、可观测性等关键环节，旨在提升代码质量、降低维护成本、保障系统稳定性。

本手册适用于所有软件研发人员，新员工入职必读。

## 2. 编码规范

### 2.1 通用原则

| 原则 | 说明 |
|------|------|
| **可读性优先** | 代码是写给人看的，机器执行只是副作用 |
| **单一职责** | 一个函数/类只做一件事 |
| **DRY** | Don't Repeat Yourself |
| **KISS** | Keep It Simple, Stupid |
| **YAGNI** | You Aren't Gonna Need It |

### 2.2 命名规范

**变量**：
```typescript
// ✅ 好
const userName = 'alice'
const isActive = true
const maxRetryCount = 3

// ❌ 差
const u = 'alice'           // 无意义缩写
const flag = true           // 含义不清
const n = 3                 // 单字母
```

**函数**：
```typescript
// ✅ 动词开头，描述动作
function getUserById(id: string): User
function calculateTotalPrice(items: Item[]): number
function isEmailValid(email: string): boolean

// ❌ 名词或不清晰
function user() { }         // 名称是名词
function process() { }      // 含义模糊
```

**类**：
```typescript
// ✅ 名词，PascalCase
class UserRepository { }
class PaymentService { }
class EmailValidator { }
```

**常量**：
```typescript
// ✅ 全大写，下划线分隔
const MAX_RETRY_COUNT = 3
const API_BASE_URL = 'https://api.example.com'
const DEFAULT_TIMEOUT_MS = 5000
```

### 2.3 函数设计

**长度控制**：
- 建议 20-30 行以内
- 超过 50 行应考虑拆分

**参数控制**：
- 最多 3-4 个参数
- 超过时使用对象传参

```typescript
// ✅ 好
function createUser(options: {
  name: string
  email: string
  age?: number
  role?: UserRole
}): Promise<User> { /* ... */ }

// ❌ 差
function createUser(name: string, email: string, age: number, 
                    role: UserRole, active: boolean, ...): Promise<User>
```

**返回值**：
- 明确类型，避免 `any`
- 错误用异常或 Result 类型，不要用魔术数字

### 2.4 注释规范

```typescript
// ✅ 解释"为什么"，而非"是什么"
// 使用 200ms 而非 50ms：避免触发后端限流
const RETRY_DELAY_MS = 200

/**
 * 计算用户积分
 * 
 * @param userId - 用户 ID
 * @param action - 行为类型
 * @returns 积分变动量
 * @throws {UserNotFoundError} 当用户不存在时
 */
function calculatePoints(userId: string, action: Action): number { /* ... */ }
```

## 3. 版本控制

### 3.1 Git 提交规范

采用 **Conventional Commits** 规范：

```
<type>(<scope>): <subject>

<body>

<footer>
```

**类型（type）**：

| 类型 | 说明 | 示例 |
|------|------|------|
| `feat` | 新功能 | `feat(auth): 添加 OAuth 登录` |
| `fix` | Bug 修复 | `fix(api): 修复空指针异常` |
| `docs` | 文档变更 | `docs: 更新 README` |
| `style` | 格式调整 | `style: 修复 ESLint 警告` |
| `refactor` | 重构 | `refactor: 提取用户服务` |
| `perf` | 性能优化 | `perf: 优化查询性能` |
| `test` | 测试 | `test: 添加单元测试` |
| `chore` | 构建/工具 | `chore: 升级依赖` |

### 3.2 分支策略

采用 **GitFlow** 简化版：

```
main (生产)
  │
  ├── develop (开发)
  │     │
  │     ├── feature/user-login
  │     ├── feature/payment
  │     └── ...
  │
  ├── hotfix/critical-bug
  └── release/v1.2.0
```

**规则**：
- `main` 分支：只接受来自 `release` 和 `hotfix` 的合并
- `develop` 分支：日常开发集成
- `feature/*`：新功能，分支名以功能命名
- `hotfix/*`：紧急修复

### 3.3 Code Review 流程

1. **提交 PR 前**：
   - [ ] 本地通过所有测试
   - [ ] 自我 Code Review
   - [ ] 更新相关文档

2. **PR 描述**：
   ```markdown
   ## 改动说明
   简要描述本次改动
   
   ## 测试
   - [ ] 单元测试
   - [ ] 集成测试
   - [ ] 手动测试
   
   ## 截图
   （如适用）
   
   ## 关联 Issue
   Closes #123
   ```

3. **Review 检查项**：
   - [ ] 命名清晰
   - [ ] 逻辑正确
   - [ ] 边界条件处理
   - [ ] 测试覆盖
   - [ ] 无安全漏洞
   - [ ] 文档更新

## 4. 代码审查

### 4.1 审查原则

| 原则 | 说明 |
|------|------|
| **保持尊重** | 审查代码而非人 |
| **及时反馈** | 24 小时内首次响应 |
| **小步提交** | PR 不超过 400 行 |
| **明确目标** | 单一功能或修复 |
| **自动化先行** | CI 检查后再人工审查 |

### 4.2 审查清单

**功能正确性**：
- [ ] 实现了预期功能
- [ ] 边界条件处理
- [ ] 错误处理完善
- [ ] 无副作用

**代码质量**：
- [ ] 命名清晰
- [ ] 函数职责单一
- [ ] 无重复代码
- [ ] 适当抽象

**性能**：
- [ ] 无明显性能问题
- [ ] 数据库查询优化
- [ ] 大数据量处理
- [ ] 缓存使用合理

**安全**：
- [ ] 输入验证
- [ ] SQL 注入防护
- [ ] XSS 防护
- [ ] 敏感信息保护

**可维护性**：
- [ ] 适当注释
- [ ] 测试覆盖
- [ ] 文档更新
- [ ] 向后兼容

## 5. 测试策略

### 5.1 测试金字塔

```
          ╱╲
         ╱  ╲        E2E 测试 (5%)
        ╱    ╲       慢、脆弱、覆盖关键路径
       ╱──────╲
      ╱        ╲     集成测试 (25%)
     ╱          ╲    API 集成、数据库交互
    ╱────────────╲
   ╱              ╲  单元测试 (70%)
  ╱                ╲ 快速、独立、高覆盖
 ╱──────────────────╲
```

### 5.2 单元测试

**目标覆盖率**：核心模块 > 80%，工具函数 100%

```typescript
// 示例：Jest + TypeScript
describe('calculateDiscount', () => {
  it('应返回 0 当价格为负', () => {
    expect(calculateDiscount(-100, 0.1)).toBe(0)
  })

  it('应正确应用百分比折扣', () => {
    expect(calculateDiscount(100, 0.2)).toBe(20)
  })

  it('应正确处理边界值', () => {
    expect(calculateDiscount(0, 0.5)).toBe(0)
    expect(calculateDiscount(100, 0)).toBe(0)
  })

  it('应在折扣率超 1 时抛错', () => {
    expect(() => calculateDiscount(100, 1.5)).toThrow('Invalid discount')
  })
})
```

### 5.3 集成测试

```python
# 示例：API 集成测试
def test_create_user_api():
    response = client.post("/api/users", json={
        "name": "Alice",
        "email": "alice@example.com"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Alice"
    assert "id" in data
```

### 5.4 E2E 测试

使用 Playwright/Cypress：

```typescript
// Playwright 示例
test('用户登录流程', async ({ page }) => {
  await page.goto('https://example.com/login')
  await page.fill('input[name=email]', 'alice@example.com')
  await page.fill('input[name=password]', 'password')
  await page.click('button[type=submit]')
  await expect(page).toHaveURL('https://example.com/dashboard')
})
```

## 6. 持续集成与部署

### 6.1 CI Pipeline

```yaml
# GitHub Actions 示例
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20' }
      - run: npm ci
      - run: npm run lint
      - run: npm run typecheck
      - run: npm test
      - run: npm run build
```

### 6.2 部署策略

| 环境 | 用途 | 部署方式 |
|------|------|---------|
| dev | 开发联调 | 自动部署 |
| staging | 预发布验证 | 自动部署 |
| prod | 生产环境 | 手动审批 + 金丝雀 |

**金丝雀发布**：
1. 1% 流量 → 监控 30 分钟
2. 10% 流量 → 监控 1 小时
3. 50% 流量 → 监控 2 小时
4. 100% 流量

**回滚机制**：
- 一键回滚到上一版本
- 回滚时间 < 5 分钟
- 自动回滚触发条件：错误率 > 1%

## 7. 可观测性

### 7.1 三大支柱

| 支柱 | 含义 | 工具 |
|------|------|------|
| **日志 (Logs)** | 离散事件 | ELK, Loki |
| **指标 (Metrics)** | 数值序列 | Prometheus, Grafana |
| **追踪 (Traces)** | 请求链路 | Jaeger, Zipkin |

### 7.2 日志规范

```typescript
// 结构化日志
logger.info('user.login', {
  userId: '12345',
  ip: '192.168.1.1',
  userAgent: 'Mozilla/5.0...',
  duration_ms: 234
})

// ❌ 不规范
console.log('用户登录成功')
```

**日志级别**：
- `DEBUG`：调试信息，生产关闭
- `INFO`：常规信息
- `WARN`：警告，需关注
- `ERROR`：错误，需处理
- `FATAL`：致命错误

### 7.3 关键指标

**RED 方法**（服务）：
- **R**ate：请求速率
- **E**rrors：错误率
- **D**uration：延迟

**USE 方法**（资源）：
- **U**tilization：使用率
- **S**aturation：饱和度
- **E**rrors：错误数

**业务指标**：
- DAU/MAU
- 转化率
- 客单价
- 留存率

## 8. 安全开发

### 8.1 OWASP Top 10（2025）

| 排名 | 风险 | 防护措施 |
|------|------|---------|
| 1 | Broken Access Control | 最小权限原则、RBAC |
| 2 | Cryptographic Failures | HTTPS、加密敏感数据 |
| 3 | Injection | 参数化查询、ORM |
| 4 | Insecure Design | 威胁建模、安全设计 |
| 5 | Security Misconfiguration | 加固配置、定期审计 |
| 6 | Vulnerable Components | 依赖扫描、及时更新 |
| 7 | Auth Failures | MFA、限流、密码策略 |
| 8 | Software/Data Integrity | 签名验证、审计日志 |
| 9 | Logging Failures | 完善日志、告警 |
| 10 | SSRF | 输入验证、网络隔离 |

### 8.2 输入验证

```typescript
// ✅ 使用 zod 等库做验证
import { z } from 'zod'

const userSchema = z.object({
  name: z.string().min(1).max(100),
  email: z.string().email(),
  age: z.number().int().min(0).max(150).optional()
})

function createUser(input: unknown) {
  const data = userSchema.parse(input)  // 验证失败抛错
  // ... 安全处理后的 data
}
```

### 8.3 敏感信息保护

- 密码：bcrypt（cost=12）+ 永不记录明文
- API Key：环境变量 + 密钥管理服务
- 日志：脱敏处理（手机号、身份证、邮箱）
- 传输：全站 HTTPS

## 9. 故障复盘

### 9.1 复盘模板

```markdown
# 故障复盘报告

## 1. 故障概述
- **发生时间**：2026-06-12 14:30
- **恢复时间**：2026-06-12 15:45
- **影响时长**：1 小时 15 分钟
- **影响范围**：所有用户无法登录
- **影响用户数**：约 5,000

## 2. 故障时间线
- 14:30 监控告警：登录接口错误率飙升
- 14:35 值班响应
- 14:40 定位为数据库连接池耗尽
- 14:50 重启服务，临时恢复
- 15:00 修复配置，重新发布
- 15:45 全量恢复

## 3. 根因分析
直接原因：数据库连接池配置过小（10），无法应对流量高峰。
根本原因：
1. 缺乏容量评估机制
2. 监控告警阈值设置不合理
3. 缺少压测环节

## 4. 改进措施
- [ ] @人员1 - 调整连接池到 50 - 截止 6/15
- [ ] @人员2 - 添加压测到 CI - 截止 6/20
- [ ] @人员3 - 完善容量评估文档 - 截止 6/25

## 5. 经验教训
- 关键参数必须有监控和告警
- 重大变更前必须压测
- 故障响应 SOP 需要更明确
```

### 9.2 复盘原则

- **对事不对人**：focus on system, not people
- **追根因**：不只解决表象
- **行动落地**：每条改进有 owner 和 deadline
- **公开透明**：所有团队可学习

## 10. 参考资料

1. Robert C. Martin. *Clean Code*. 2008.
2. Robert C. Martin. *Clean Architecture*. 2017.
3. Eric Evans. *Domain-Driven Design*. 2003.
4. Martin Fowler. *Refactoring*. 2nd Edition. 2018.
5. Google Engineering Practices: <https://google.github.io/eng-practices/>
6. OWASP Top 10: <https://owasp.org/Top10/>
7. Conventional Commits: <https://www.conventionalcommits.org/>

## 索引

### 概念索引

- **A**: API, ACID, AOP
- **B**: Branching, Build
- **C**: CI/CD, Code Review, Coupling
- **D**: DDD, DRY, Deployment
- **E**: E2E, ESLint, Event Sourcing
- **F**: FAAS, Fault Tolerance
- **G**: GitFlow, GRAFANA
- **H**: HPA, Helm, HTTP
- **I**: IaC, Idempotency, Index
- **J**: JWT, JSON Schema
- **K**: K8s, Kafka
- **L**: Linting, Logging, LRU
- **M**: Microservices, Monitoring, MVC
- **N**: N+1, NFR, NoSQL
- **O**: OAuth, Observability, ORM
- **P**: PR, Pact (Contract Testing), Profiling
- **Q**: QPS, Quality, Queue
- **R**: RBAC, Refactoring, REST
- **S**: SLA, SOLID, SQL
- **T**: TDD, Tracing, TS
- **U**: UML, Unit Test, Uptime
- **V**: Versioning, VCS, Vite
- **W**: Webhook, WebSocket
- **Y**: YAGNI

### 工具索引

| 工具 | 用途 |
|------|------|
| Git | 版本控制 |
| GitHub/GitLab | 协作平台 |
| ESLint/Prettier | 代码规范 |
| Jest/Vitest | 单元测试 |
| Playwright/Cypress | E2E 测试 |
| Docker | 容器化 |
| K8s | 编排 |
| Prometheus | 监控 |
| Grafana | 可视化 |
| ELK/Loki | 日志 |
| Jaeger | 链路追踪 |
| Sentry | 错误追踪 |
| OWASP ZAP | 安全扫描 |

---

**修订记录**

| 版本 | 日期 | 修订内容 |
|------|------|---------|
| v1.0 | 2026-06-12 | 初版发布 |
