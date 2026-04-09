# GatherCast — 实施计划

> 规则：每步小而具体，只写指令，不写代码。每步含验证测试。完成一步后更新 progress.md，再继续下一步。

---

## 阶段一：项目脚手架

### Step 1：初始化目录结构与 Docker Compose

1. 创建根目录结构：
   ```
   GatherCast/
     backend/
     frontend/
     docker-compose.yml
     .env.example
   ```
2. 在 `docker-compose.yml` 中定义 4 个服务：`api`（FastAPI）、`web`（Next.js）、`db`（PostgreSQL 16）、`redis`（Redis 7）
3. 创建 `.env.example`，列出所有需要的环境变量：`DATABASE_URL`, `REDIS_URL`, `ANTHROPIC_API_KEY`, `SECRET_KEY`
4. **验证**：运行 `docker compose up db redis`，确认两个服务正常启动

---

### Step 2：初始化 FastAPI 后端

1. 在 `backend/` 下创建 `pyproject.toml`，使用 `uv` 管理依赖，添加核心依赖：fastapi, uvicorn, sqlalchemy, asyncpg, alembic, pydantic, redis, python-dotenv, loguru
2. 创建目录结构：`app/routers/`, `app/services/`, `app/models/`, `app/schemas/`, `app/connectors/`, `app/publishers/`, `app/core/`
3. 创建 `app/core/config.py`，用 pydantic BaseSettings 加载所有环境变量
4. 创建 `app/core/database.py`，配置 SQLAlchemy 异步 engine 和 session
5. 创建 `app/main.py`，注册一个 `GET /health` 接口返回 `{"status": "ok"}`
6. **验证**：`uv run uvicorn app.main:app`，访问 `http://localhost:8000/health` 返回 200

---

### Step 3：初始化 Next.js 前端

1. 在 `frontend/` 下初始化 Next.js 14 项目（TypeScript + TailwindCSS + App Router）
2. 安装依赖：shadcn/ui, lucide-react, swr, zustand, axios
3. 初始化 shadcn/ui（`npx shadcn@latest init`）
4. 创建 `lib/api.ts`，配置 axios 实例，baseURL 指向 FastAPI
5. 创建占位页面 `/app/page.tsx`，显示 "GatherCast" 标题
6. **验证**：`npm run dev`，浏览器访问 `http://localhost:3000` 正常显示

---

## 阶段二：数据库与数据模型

### Step 4：建立数据库 Schema

1. 在 `app/models/` 中创建以下 SQLAlchemy 模型文件：
   - `source.py`：Source 表（id, name, type, url, tags, fetch_interval_minutes, is_active, last_fetched_at, created_at）
   - `item.py`：Item 表（id, source_id, title, content, url, url_hash, author, published_at, fetched_at, ai_summary, ai_tags, relevance_score, is_read, is_starred）
   - `post.py`：Post 表（id, title, content_md, status, created_at, updated_at）
   - `platform.py`：Platform 表（id, name, type, encrypted_credentials, is_active）
   - `publish_log.py`：PublishLog 表（id, post_id, platform_id, platform_url, status, published_at, error_msg）
   - `user_preference.py`：UserPreference 表（id, interest_keywords, interest_topics, summary_language）
2. 为 Item 表的 `(title || ' ' || content)` 添加 PostgreSQL `tsvector` 索引
3. 为 Item 表的 `url_hash` 添加唯一索引
4. 配置 Alembic，生成初始 migration 文件
5. **验证**：运行 `alembic upgrade head`，在 psql 中 `\dt` 查看所有表已创建

---

### Step 5：Pydantic Schemas

1. 在 `app/schemas/` 中为每个模型创建对应 schema 文件：request schema（创建/更新）和 response schema（返回字段）
2. 所有 response schema 继承自统一的 `BaseResponse`，包含 `id`, `created_at`
3. **验证**：编写 pytest 单元测试，验证 schema 的序列化/反序列化正确

---

## 阶段三：信息源管理 API

### Step 6：Sources CRUD API

1. 在 `app/services/source_service.py` 实现：`create_source`, `get_sources`, `get_source_by_id`, `update_source`, `delete_source`
2. 在 `app/routers/sources.py` 创建路由，挂载到 `/api/v1/sources`
3. 所有接口返回格式：`{"data": ..., "error": null}`
4. **验证**：用 pytest + httpx AsyncClient 测试 CRUD 接口（创建、查询、更新、删除）

---

### Step 7：Sources 管理前端页面

1. 创建 `/app/sources/page.tsx`，展示信息源列表（shadcn Table 组件）
2. 添加"添加信息源"对话框（shadcn Dialog），包含：名称、类型下拉（rss/webpage/xiaohongshu）、URL 输入、标签输入、抓取频率
3. 用 SWR 调用 `GET /api/v1/sources` 获取列表
4. 实现删除、启用/禁用开关
5. **验证**：手动测试添加一个 RSS 源，列表正确展示

---

## 阶段四：内容抓取引擎

### Step 8：RSS 抓取连接器

1. 创建 `app/connectors/rss_connector.py`，实现 `fetch_rss(source: Source) -> List[ItemCreate]`：
   - 用 fastfeedparser 解析 feed
   - 先用 RSS 自带的 `description/summary` 字段填充 `content`（立即可用）
   - 后台用 trafilatura 预抓完整正文（asyncio.Semaphore 限制最大并发 5，避免被封）
   - 生成 url_hash（md5 of url）
2. 创建 `app/services/fetcher_service.py`，实现 `fetch_and_store(source_id)`：
   - 调用对应 connector
   - 检查 Redis SET 去重（key: `url_hash:set`）
   - 批量写入 Item 表（先写 RSS 摘要，`full_content_fetched=False`）
   - 异步补全正文后更新 `content` 字段，设 `full_content_fetched=True`
   - 更新 Source.last_fetched_at
3. 创建 `app/connectors/xiaohongshu_connector.py`，实现小红书笔记抓取：
   - 使用 `httpx` + cookie 模拟登录抓取用户主页笔记列表
   - 提取标题、正文、图片链接、发布时间
   - 备注：小红书无官方 API，需用户提供登录 cookie，存入 source.config JSON 字段
4. **验证**：对一个真实 RSS URL 运行 fetcher，确认：①内容立即写入数据库 ②5 分钟后 full_content_fetched 变为 True

---

### Step 9：APScheduler 定时任务

1. 创建 `app/core/scheduler.py`，初始化 APScheduler（AsyncIOScheduler）
2. 添加定时任务：每 5 分钟扫描所有 `is_active=True` 的 Source，调用 `fetch_and_store`
3. 在 `app/main.py` 的 lifespan 中启动/关闭 scheduler
4. **验证**：启动服务，等待一个抓取周期，确认 Item 表有新数据进入

---

## 阶段五：AI 摘要与信息流

### Step 10：AI 摘要服务

1. 创建 `app/services/ai_service.py`，实现 `generate_summary(content: str) -> str`：
   - 调用 Claude API（claude-haiku-4-5，控制成本）
   - Prompt：给定文章内容，生成 3~5 句中文摘要
   - 同时生成关键词标签列表
   - 实现批量处理：每次最多处理 20 条未摘要的 Item
   - 未生成摘要前，`ai_summary` 为 null，前端显示 RSS 自带摘要 + "AI 处理中" 角标
2. 将 AI 处理任务加入 APScheduler（每 10 分钟运行一次）
3. **验证**：手动触发一次 AI 处理，确认 Item 的 ai_summary 和 ai_tags 字段已填充

---

### Step 11：Feed 查询 API

1. 在 `app/services/feed_service.py` 实现：
   - `get_feed(page, size, source_ids, tags, is_read, date_from)` → 分页返回 Item 列表
   - `get_item_detail(item_id)` → 返回单条完整内容
   - `mark_read(item_id)` / `mark_starred(item_id)`
2. 在 `app/routers/feed.py` 创建路由，挂载到 `/api/v1/feed`
3. **验证**：pytest 测试分页、过滤、已读标记接口

---

### Step 12：全文搜索 API

1. 在 Step 4 的 Item 模型中，为 title、content、ai_summary 添加 `pg_trgm` GIN 索引：
   - 在 alembic migration 中执行 `CREATE EXTENSION IF NOT EXISTS pg_trgm`
   - 为 `title`, `content`, `ai_summary` 分别创建 `gin_trgm_ops` 索引
2. 在 `app/services/search_service.py` 实现 `search(query: str, page, size)`：
   - 使用 `ILIKE '%query%'` 配合 `pg_trgm` 索引加速，支持中英文模糊匹配
   - 联合搜索 title、content、ai_summary 三个字段（OR 关系）
   - 返回按相关度（匹配字段权重）排序的分页结果
3. 挂载到 `/api/v1/search`
4. **验证**：写入含中文的测试数据，搜索中文关键词，确认返回正确结果且响应 < 500ms

---

## 阶段六：信息流前端

### Step 13：Feed 主页

1. 创建 `/app/feed/page.tsx`（或设为默认首页）
2. 左侧栏：信息源列表 + 标签过滤（shadcn Checkbox）
3. 主区域：信息流卡片列表（虚拟滚动或分页），每张卡片显示：来源图标、标题、摘要（优先显示 ai_summary；若 ai_summary 为 null 则显示 RSS description + "AI 处理中" badge）、时间、原文链接按钮
4. 卡片点击展开：显示完整 AI 摘要和操作（标记已读、收藏、跳转原文）
5. 用 SWR 分页加载，支持无限滚动
6. **验证**：手动添加 RSS 源并等待抓取，确认信息流正常展示 AI 摘要

---

### Step 14：搜索页面

1. 创建 `/app/search/page.tsx`
2. 搜索框 + 过滤器（来源、时间范围）
3. 结果列表复用 Feed 卡片组件
4. 搜索词高亮（简单字符串匹配高亮）
5. **验证**：输入关键词，结果正确返回

---

## 阶段七：写作与发布

### Step 15：Markdown 编辑器

1. 安装 `@uiw/react-md-editor`
2. 创建 `/app/write/page.tsx`，使用 dynamic import 加载编辑器（禁用 SSR）
3. 实现草稿自动保存（debounce 2s，调用 POST/PUT `/api/v1/posts`）
4. 草稿列表侧栏
5. 在 `app/routers/posts.py` 实现草稿 CRUD API
6. **验证**：写入内容，刷新页面后内容仍存在

---

### Step 16：AI 写作助手

1. 在 `app/routers/ai.py` 实现 `POST /api/v1/ai/assist`，接收 `{text, action}`，action 为：`polish`/`expand`/`shorten`/`rewrite`
2. 调用 Claude API 处理后返回结果
3. 前端：编辑器中选中文字后出现浮动工具栏，点击操作类型，结果替换选中文字
4. **验证**：选中一段文字，点击"润色"，确认文字被 AI 改写

---

### Step 17：平台配置

1. 创建 `/app/settings/page.tsx`，发布平台配置区
2. 实现 `app/routers/platforms.py`：CRUD 管理发布平台
3. 平台类型支持：`twitter`、`webhook`、`xiaohongshu`、`custom`
   - `custom` 类型允许用户自定义：平台名称、HTTP POST URL、请求头（JSON）、body 模板（支持 `{{title}}`、`{{content}}` 占位符）
4. API Key 等凭证使用 Fernet 加密后存入 `encrypted_credentials`
5. 实现"测试连接"按钮，验证凭证有效性
6. **验证**：添加一个 Webhook 平台和一个 custom 平台，测试连接均返回成功

---

### Step 18：一键发布

1. 创建 `app/publishers/base_publisher.py`：定义抽象基类 `BasePublisher`，接口为 `publish(post, credentials) -> PublishResult`
2. 创建 `app/publishers/webhook_publisher.py`：向配置的 URL POST 文章内容（继承 BasePublisher）
3. 创建 `app/publishers/twitter_publisher.py`：用 tweepy 发布推文（长文截断+链接，继承 BasePublisher）
4. 创建 `app/publishers/xiaohongshu_publisher.py`：通过 cookie 模拟发布小红书笔记（继承 BasePublisher；无官方 API，需用户提供登录态 cookie）
5. 创建 `app/publishers/custom_publisher.py`：读取平台配置的 URL + headers + body 模板，渲染后 POST（继承 BasePublisher）
6. 创建 `app/services/publish_service.py`：根据平台 type 路由到对应 publisher，并发执行多平台发布，写入 PublishLog
7. 在 `app/routers/publish.py` 实现 `POST /api/v1/publish`，接收 `{post_id, platform_ids}`
8. 前端：编辑器右上角"发布"按钮，弹出平台选择对话框，展示各平台发布状态
9. **验证**：发布一篇草稿到 Webhook，确认 publish_log 记录 `status=success`；发布到不存在的 URL，确认 publish_log 记录 `status=failed` 和 error_msg

---

## 阶段八：用户偏好与完善

### Step 19：兴趣配置

1. 在 `app/routers/preferences.py` 实现偏好设置 CRUD
2. 将用户兴趣关键词/主题整合到 AI 摘要 Prompt 中，生成相关度评分
3. Feed 页面支持按相关度排序
4. **验证**：配置兴趣关键词"AI"，确认相关内容的 relevance_score 更高

---

### Step 20：端到端联调与 Docker 化

1. 编写完整 `docker-compose.yml`（含环境变量、端口映射、volume 挂载）
2. 编写 `backend/Dockerfile` 和 `frontend/Dockerfile`
3. 确保 `docker compose up` 一键启动全部服务
4. 编写 `README.md`，说明本地启动步骤
5. **验证**：全新环境 `docker compose up`，完整走通"添加 RSS 源 → 抓取 → 查看摘要 → 写文章 → 发布"全流程

---

## 优先级说明

- **Must（MVP）**：Step 1–18
- **Should（完善）**：Step 19–20
- **后期迭代**：Twitter/X 抓取、Telegram、YouTube、微信公众号发布、SaaS 多用户
