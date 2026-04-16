# GatherCast

个人信息聚合与内容分发平台。从多个信息源（RSS、网页、小红书）自动抓取内容，通过 Claude AI 生成摘要，并支持一键发布到 Webhook、Twitter/X、小红书等平台。

## 功能

- **信息流**：订阅 RSS/Atom 源，自动抓取去重，展示 AI 摘要（未生成前显示 RSS 原摘要）
- **全文搜索**：pg_trgm 中英文全文检索，支持标题/正文/AI 摘要联合搜索
- **AI 处理**：Claude Haiku 批量生成中文摘要 + 关键词标签，结合兴趣关键词计算相关度评分
- **写作编辑**：Markdown 编辑器（实时预览），草稿自动保存
- **AI 写作助手**：选中文字后一键润色 / 扩写 / 精简 / 改写（Claude Sonnet）
- **多平台发布**：Webhook、自定义 HTTP、Twitter/X、小红书（并发发布 + 发布日志）
- **兴趣偏好**：配置关键词和话题，影响 AI 相关度评分

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | FastAPI + SQLAlchemy 2.0（异步）+ PostgreSQL 16 |
| 缓存/去重 | Redis（URL hash SET） |
| 调度 | APScheduler（每 5 分钟抓取，每 10 分钟 AI 处理） |
| 搜索 | pg_trgm GIN 索引 + ILIKE |
| AI | Anthropic Claude API（Haiku 摘要，Sonnet 写作助手） |
| 前端 | Next.js 16 App Router + TypeScript + TailwindCSS |
| UI | base-ui + shadcn/ui 风格组件 |
| 状态管理 | SWR（数据获取）+ Zustand（客户端状态） |

## 目录结构

```
GatherCast/
├── backend/
│   ├── app/
│   │   ├── connectors/      # 信息源抓取（RSS、小红书等）
│   │   ├── core/            # 配置、数据库、Redis、调度器、加密
│   │   ├── models/          # SQLAlchemy ORM 模型
│   │   ├── publishers/      # 发布适配器（Webhook、Twitter 等）
│   │   ├── routers/         # FastAPI 路由
│   │   ├── schemas/         # Pydantic 请求/响应 Schema
│   │   └── services/        # 业务逻辑
│   ├── alembic/             # 数据库迁移
│   └── tests/               # pytest 测试（106 个）
├── frontend/
│   ├── app/                 # Next.js App Router 页面
│   │   ├── feed/            # 信息流主页
│   │   ├── search/          # 全文搜索
│   │   ├── sources/         # 信息源管理
│   │   ├── write/           # Markdown 编辑器
│   │   ├── settings/        # 发布平台配置
│   │   └── preferences/     # 兴趣偏好
│   ├── components/          # 可复用组件
│   ├── lib/                 # API 客户端
│   └── store/               # Zustand 状态
├── memory-bank/             # 项目设计文档
└── docker-compose.yml       # 容器化配置（PostgreSQL + Redis + API + Web）
```

## 快速启动（Docker Compose）

推荐方式，一条命令启动全部服务。

### 前置条件

- Docker 和 Docker Compose
- AI 服务的 API Key（Anthropic 或 OpenAI 兼容服务）

### 1. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，填写必填项：

```env
# 选项 1：Anthropic Claude
ANTHROPIC_API_KEY=sk-ant-你的key

# 选项 2：OpenAI 兼容服务（DeepSeek / 智谱 / Moonshot / Ollama 等）
AI_PROVIDER=openai
AI_BASE_URL=https://api.deepseek.com/v1
AI_API_KEY=你的key
AI_SUMMARY_MODEL=deepseek-chat
AI_ASSIST_MODEL=deepseek-chat

# 生成加密密钥（必填）
# python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
SECRET_KEY=生成的随机密钥
```

> 注意：`.env` 中的 `DATABASE_URL`、`REDIS_URL`、`RSSHUB_URL` 使用 `localhost` 即可，Docker Compose 会在容器内自动覆盖为正确的服务名。

### 2. 启动全部服务

```bash
docker compose up -d --build
```

首次启动需拉取镜像和构建，视网络情况需要几分钟。

### 3. 初始化数据库

首次启动后运行数据库迁移：

```bash
docker compose exec api uv run alembic upgrade head
```

### 4. 访问服务

| 服务 | 地址 | 说明 |
|---|---|---|
| 前端 | http://localhost:3000 | Next.js 主界面 |
| 后端 API | http://localhost:8000 | FastAPI（文档：/docs） |
| RSSHub | http://localhost:1200 | RSS 订阅源生成 |

### 常用命令

```bash
docker compose up -d          # 后台启动
docker compose down            # 停止并移除容器
docker compose logs -f api     # 查看后端日志
docker compose logs -f web     # 查看前端日志
docker compose restart api     # 重启单个服务
docker compose ps              # 查看运行状态
```

### 数据持久化

PostgreSQL 和 Redis 数据通过 Docker Volume 持久化，`docker compose down` 不会丢失数据。如需完全清除：

```bash
docker compose down -v         # 停止并删除数据卷
```

---

## 本地启动（不用 Docker）

适合开发调试，需要自行安装和管理 PostgreSQL、Redis。

### 前置条件

- Python 3.11+、uv（包管理器）
- Node.js 18+
- PostgreSQL 16、Redis 7（本地服务）
- AI 服务的 API Key

### 1. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，填写 API Key 和 SECRET_KEY（同上）。本地启动时确保以下地址指向本地服务：

```env
DATABASE_URL=postgresql+asyncpg://gathercast:gathercast@localhost:5432/gathercast
REDIS_URL=redis://localhost:6379/0
RSSHUB_URL=http://localhost:1200
```

### 2. 初始化数据库

```bash
# 创建数据库和用户
psql -U postgres -c "CREATE USER gathercast WITH PASSWORD 'gathercast';"
psql -U postgres -c "CREATE DATABASE gathercast OWNER gathercast;"

# 安装依赖并运行迁移
cd backend
uv sync
uv run alembic upgrade head
```

### 3. 启动 RSSHub（可选，用 Docker 单独跑）

```bash
docker run -d --name rsshub -p 1200:1200 -e NODE_ENV=production diygod/rsshub:latest
```

### 4. 启动后端

```bash
cd backend
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

API 文档：http://localhost:8000/docs

### 5. 启动前端

```bash
cd frontend
npm install
npm run dev -- --port 3000
```

访问：http://localhost:3000

## 使用流程

1. **添加信息源** → `/sources` → 填写 RSS URL（如 `https://hnrss.org/frontpage`）
2. **抓取内容** → 点击手动触发，或等待 5 分钟自动调度
3. **查看信息流** → `/feed` → 左侧按信息源过滤，点击卡片展开 AI 摘要
4. **搜索文章** → `/search` → 输入中英文关键词
5. **写文章** → `/write` → Markdown 编辑，2 秒自动保存草稿
6. **配置发布平台** → `/settings` → 添加 Webhook / Twitter / 自定义 HTTP
7. **发布** → 写作页点「发布」→ 选择平台 → 确认
8. **配置兴趣** → `/preferences` → 填写关键词，AI 摘要时自动计算相关度

## 示例展示

![GatherCast 信息流示例](images/usage.png)

上图展示了 GatherCast 的信息流界面，包含多个信息源的内容卡片，每个卡片显示标题、来源、发布时间等信息。

## API 端点

| 方法 | 路径 | 说明 |
|---|---|---|
| GET/POST | `/api/v1/sources` | 信息源列表 / 创建 |
| POST | `/api/v1/sources/{id}/fetch` | 手动触发抓取 |
| GET | `/api/v1/feed` | 信息流（支持分页、过滤） |
| POST | `/api/v1/feed/{id}/read` | 标记已读 |
| POST | `/api/v1/feed/{id}/star` | 收藏 |
| GET | `/api/v1/search?q=关键词` | 全文搜索 |
| GET/POST | `/api/v1/posts` | 草稿列表 / 创建 |
| POST | `/api/v1/ai/assist` | AI 写作助手 |
| GET/POST | `/api/v1/platforms` | 发布平台 CRUD |
| POST | `/api/v1/platforms/{id}/test` | 测试平台连接 |
| POST | `/api/v1/publish` | 发布到多平台 |
| GET/PATCH | `/api/v1/preferences` | 兴趣偏好配置 |

## 运行测试

```bash
cd backend
source .venv/bin/activate
pytest                     # 运行全部 106 个测试
pytest tests/test_feed_api.py -v   # 运行指定测试文件
```

## 安全说明

- 平台 API Key / Cookie 使用 Fernet 对称加密存储，密钥由 `SECRET_KEY` 派生
- 所有外部输入经 Pydantic Schema 验证
- 数据库查询使用参数化，无 SQL 拼接
- 本项目为个人本地工具，无内置认证系统
