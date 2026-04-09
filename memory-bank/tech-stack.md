# GatherCast — 技术栈文档

> 胶水编程思路：优先复用成熟 GitHub 组件，不造轮子，保持最简但健壮。

---

## 一、后端（Python）

### 核心框架

| 组件 | 库 | 用途 |
|------|----|------|
| Web 框架 | `fastapi` | API 路由、依赖注入、自动文档 |
| 数据验证 | `pydantic v2` | 内置于 FastAPI，请求/响应 schema |
| ASGI 服务器 | `uvicorn` | 运行 FastAPI |
| ORM | `sqlalchemy 2.0` | 异步数据库操作 |
| 数据库迁移 | `alembic` | schema 版本管理 |
| PostgreSQL 驱动 | `asyncpg` | 异步 PostgreSQL 连接 |
| Redis 客户端 | `redis[asyncio]` | 缓存、去重、限速 |

### 信息抓取

| 组件 | 库 | 用途 |
|------|----|------|
| RSS 解析 | `fastfeedparser` | 比 feedparser 快 10x，支持 RSS/Atom/RDF |
| 正文提取 | `trafilatura` | 从 HTML 提取正文，精度最高 |
| 异步 HTTP | `httpx[http2]` | 抓取网页、调用平台 API |
| 反爬代理 | `curl_cffi` | 模拟浏览器 TLS 指纹，绕过简单反爬 |
| JS 渲染 | `playwright` | 仅用于必须 JS 渲染的源（按需启用） |

### 后台任务

| 组件 | 库 | 用途 |
|------|----|------|
| 定时任务 | `apscheduler` | 定时触发各信息源抓取任务 |
| 异步任务 | Python `asyncio` | 并发抓取多个源 |

### AI 集成

| 组件 | 库 | 用途 |
|------|----|------|
| Claude API | `anthropic` | 摘要生成、写作助手 |
| Token 计算 | `tiktoken`（可选）| 控制 prompt 长度和成本 |

### 平台发布

| 平台 | 库/方案 |
|------|---------|
| Twitter/X | `tweepy`（官方 API v2）|
| 自定义 Webhook | `httpx` POST 请求 |
| 微信公众号 | `wechatpy`（后期迭代）|
| Medium | Medium REST API + `httpx` |
| 知乎 / Substack | 后期迭代 |

### 工具库

| 组件 | 库 | 用途 |
|------|----|------|
| 环境变量 | `python-dotenv` | 本地开发 .env 管理 |
| 凭证加密 | `cryptography` (Fernet) | 加密存储平台 API Key |
| 全文搜索 | PostgreSQL `tsvector` | 内置全文搜索，无需 Elasticsearch |
| URL 去重 | Redis `SET` + hash | 防止重复抓取 |
| 日志 | `loguru` | 结构化日志，比标准库好用 |

---

## 二、前端（Next.js）

### 核心框架

| 组件 | 库 | 用途 |
|------|----|------|
| 框架 | `next.js 14`（App Router）| SSR + CSR，适合内容阅读场景 |
| 样式 | `tailwindcss` | 快速 UI 开发 |
| UI 组件库 | `shadcn/ui` | 基于 Radix UI，无样式锁定，可定制 |
| 图标 | `lucide-react` | shadcn 默认图标集 |

### 数据管理

| 组件 | 库 | 用途 |
|------|----|------|
| 服务端数据获取 | `swr` | 自动缓存、重验证，适合信息流 |
| 全局状态 | `zustand` | 轻量状态管理（筛选条件、用户配置）|
| HTTP 客户端 | `axios` | 调用 FastAPI 接口 |

### 编辑器

| 组件 | 库 | 用途 |
|------|----|------|
| Markdown 编辑器 | `@uiw/react-md-editor` | 双栏预览，GFM 支持，轻量 4.6kB |
| 代码高亮 | `highlight.js` | Markdown 代码块高亮 |

> Next.js 中需用 `dynamic import` 禁用 SSR 加载 react-md-editor

---

## 三、基础设施

### 本地运行

```yaml
# docker-compose.yml 中的服务
services:
  - api        # FastAPI + Uvicorn
  - web        # Next.js
  - db         # PostgreSQL 16
  - redis      # Redis 7
  - scheduler  # APScheduler 进程（可合并到 api）
```

### 数据库

- **PostgreSQL 16**：主数据存储 + 全文搜索（`pg_trgm` + `tsvector`）
- **Redis 7**：URL 去重 Set、API 限速计数器、会话缓存

---

## 四、开发工具

| 工具 | 用途 |
|------|------|
| `uv` | Python 包管理（比 pip 快 10-100x）|
| `ruff` | Python linter + formatter |
| `pytest` + `httpx` | API 单元测试 |
| `docker compose watch` | 热重载开发环境 |

---

## 五、组件依赖关系

```
信息源
  └─► fastfeedparser / trafilatura / httpx
        └─► APScheduler（定时）
              └─► SQLAlchemy → PostgreSQL
              └─► Redis（去重）
              └─► anthropic（AI 摘要）

用户操作（Next.js）
  └─► FastAPI
        ├─► PostgreSQL（查询/搜索）
        ├─► anthropic（写作助手）
        └─► tweepy / httpx（发布）
```

---

## 六、不引入的东西（及原因）

| 排除 | 原因 |
|------|------|
| Celery | 自用阶段 APScheduler 够用，Celery 引入 broker 复杂度 |
| Elasticsearch | PostgreSQL 全文搜索满足需求，避免多余服务 |
| GraphQL | REST 对此项目足够，GraphQL 过度设计 |
| Kubernetes | 单机 Docker Compose 跑自用工具 |
| Prisma | 已有 SQLAlchemy，不引入多语言 ORM |
