# GatherCast — 开发进度

> 每完成一个 Step，在此记录。格式：Step 编号、完成内容、关键决策。

---

## 已完成

### 前期规划（2026-04-08）
- 完成 `program-design-document.md`（MVP 范围确定）
- 完成 `tech-stack.md`（技术选型确定）
- 完成 `implementation-plan.md`（20 步实施计划）
- 完成 `CLAUDE.md`（Agent 代码规则，含 Always 规则）
- 建立 `memory-bank/` 目录结构

---

## 已完成 Step

### Step 1：初始化目录结构（2026-04-08）
- 创建 `backend/`、`frontend/` 目录
- 创建 `docker-compose.yml`（db/redis/api/web 四服务）
- 创建 `.env.example` 和 `.env`（含所有环境变量）
- 创建 `.gitignore`
- **决策**：Docker Hub 国内网络不通，跳过容器化，改用本地 PostgreSQL + Redis 直连开发；Docker 配置保留供后续使用

### Step 2：初始化 FastAPI 后端（2026-04-08）
- 创建 `backend/` 完整目录结构（routers/services/models/schemas/connectors/publishers/core）
- `pyproject.toml`：uv 管理依赖，Python 3.11，含所有核心库
- `app/core/config.py`：pydantic-settings 加载 .env
- `app/core/database.py`：SQLAlchemy 2.0 异步 engine + session
- `app/core/redis.py`：asyncio redis 客户端，lifespan 管理
- `app/main.py`：FastAPI app，CORS，`/health` 接口
- **验证通过**：`GET /health` 返回 `{"status":"ok","environment":"development"}`，Redis 连接成功
- **注意**：redis 7.4+ 不需要 `[asyncio]` extra，已修正 pyproject.toml

### Step 3：初始化 Next.js 前端（2026-04-08）
- Next.js 16.2.2（App Router + TypeScript + TailwindCSS）
- 安装：swr, zustand, axios, shadcn/ui（class-variance-authority, clsx, tailwind-merge, lucide-react）
- 手动创建 `lib/utils.ts`（cn 工具函数）、`lib/api.ts`（axios 实例）
- 创建目录：components/ui, hooks, store
- `app/layout.tsx`：移除 Google Fonts（国内无法访问），改用系统 font-sans
- `app/page.tsx`：GatherCast 占位首页
- **验证通过**：`GET http://localhost:3000` 返回 200，无错误
- **注意**：shadcn init 因无法访问 ui.shadcn.com 中断，依赖已装，组件按需手动添加

### Step 4：建立数据库 Schema（2026-04-08）
- 创建 6 个 SQLAlchemy 2.0 模型：Source、Item、Post、Platform、PublishLog、UserPreference
- Item 模型含 `full_content_fetched` 字段（RSS 摘要先写，正文异步补全）
- 迁移文件中手动加 `CREATE EXTENSION IF NOT EXISTS pg_trgm`
- Item 表：title/content/ai_summary 三个 GIN trgm 索引 + url_hash 唯一约束 + source_fetched 复合索引
- Alembic 异步配置（async_engine_from_config）
- **验证通过**：7 张表全部创建，pg_trgm 扩展已启用

### Step 5：Pydantic Schemas（2026-04-08）
- 创建 SourceCreate/Update/Response、ItemResponse/Update、PostCreate/Update/Response、PlatformCreate/Update/Response、PaginatedResponse
- SourceCreate 含 type 枚举验证（rss/webpage/xiaohongshu）和 interval ≥ 5 校验
- PlatformCreate 含 type 枚举验证（twitter/webhook/xiaohongshu/custom）
- credentials 字段为明文 dict，加密在 service 层处理
- **验证通过**：18 个单元测试全部 passed（0.06s）

### Step 6：Sources CRUD API（2026-04-08）
- `source_service.py`：create/get_all/get_by_id/update/delete
- `routers/sources.py`：GET/POST/GET{id}/PATCH{id}/DELETE{id}，统一 `{data, error}` 格式
- **注意**：pytest-asyncio 需要同时设 `asyncio_default_fixture_loop_scope=session` 和 `asyncio_default_test_loop_scope=session`，否则 asyncpg 连接池跨 loop 报错
- **验证通过**：29 个测试全部 passed（含 Step 5 的 18 个 schema 测试）

### Step 7：Sources 管理前端页面（2026-04-08）
- `/app/sources/page.tsx`：Table 列表 + Dialog 添加表单 + Switch 启用/禁用 + 删除按钮
- shadcn 组件（button/input/label/badge/switch/table/dialog/select）已由 shadcn init 写入，Radix UI 依赖手动补装
- SWR 调用 `/api/v1/sources`，CRUD 操作后 `mutate` 刷新
- **验证通过**：`GET /sources` 返回 200，无编译错误

### Step 8：RSS 抓取连接器（2026-04-09）
- `app/connectors/rss_connector.py`：fetch_rss + ItemCreate(slots) + semaphore(5) + trafilatura 正文提取
- `app/services/fetcher_service.py`：fetch_and_store（Redis SET 去重，DB fallback，批量插入，background 补全正文）
- `app/core/security.py`：Fernet 加密工具
- `routers/sources.py` 新增 `POST /{id}/fetch` 手动触发端点
- **注意**：fastfeedparser 日期以 `time.struct_time` 返回，需用 `isinstance` 判断，不能用 `hasattr(timetuple)`
- **验证通过**：11 个测试全部 passed

### Step 9：APScheduler 定时任务（2026-04-09）
- `app/core/scheduler.py`：AsyncIOScheduler，fetch_all 每 5 分钟，AI 摘要每 10 分钟
- `app/main.py` lifespan 中 start/stop scheduler
- `app/services/ai_service_stub.py`：Step 10 占位
- **验证通过**：3 个测试全部 passed（含 interval 验证和 lifespan 集成测试）

### Step 10：AI 摘要服务（2026-04-09）
- `app/services/ai_service.py`：claude-haiku-4-5，批量 process_pending_summaries（每次最多 20 条）
- 提示词输出 JSON `{"summary": ..., "tags": [...]}`，注意花括号需 `{{}}` 转义
- scheduler 中替换 stub 为真实服务
- **验证通过**：7 个测试全部 passed

### Step 11：Feed 查询 API（2026-04-09）
- `app/services/feed_service.py`：get_feed（分页+多维过滤）、get_item_detail、mark_read、mark_starred
- `app/routers/feed.py`：GET /feed, GET /feed/{id}, POST /feed/{id}/read|unread|star|unstar
- **验证通过**：12 个测试全部 passed

### Step 12：全文搜索 API（2026-04-09）
- `app/services/search_service.py`：pg_trgm ILIKE，三字段 OR，相关度评分（title 权重 2）
- `app/routers/search.py`：GET /api/v1/search?q=
- 支持中文关键词搜索（pg_trgm 已在 migration 中开启）
- **验证通过**：8 个测试全部 passed，总测试 70 个全部通过

### Step 13：Feed 主页（2026-04-09）
- `app/feed/page.tsx`：左侧栏（信息源过滤 + 未读/收藏），主区信息流卡片
- `components/feed-card.tsx`：展开/折叠、收藏、已读、跳转原文
- `store/feed-store.ts`：Zustand 状态（筛选条件）
- SWR 分页 + 加载更多；优先显示 ai_summary，null 时显示 RSS 摘要 + "AI 处理中" badge
- **验证通过**：Next.js build 通过

### Step 14：搜索页面（2026-04-09）
- `app/search/page.tsx`：搜索框 + 结果列表，复用 FeedCard
- 支持中英文关键词搜索
- **验证通过**：build 通过

### Step 15：Markdown 编辑器（2026-04-09）
- `app/write/page.tsx`：@uiw/react-md-editor（dynamic import，禁用 SSR）
- 草稿侧栏 + debounce 2s 自动保存 + 手动保存
- `POST/PATCH /api/v1/posts`，10 个测试通过
- **注意**：useSearchParams 需 Suspense 包裹（Next.js 16）

### Step 16：AI 写作助手（2026-04-09）
- `app/routers/ai.py`：POST /api/v1/ai/assist，支持 polish/expand/shorten/rewrite
- 使用 claude-sonnet-4-6；anthropic 需 module-level import 才能被 mock
- 5 个测试通过；前端写页面集成发布按钮

### Step 17：平台配置（2026-04-09）
- `app/services/platform_service.py`：Fernet 加密存储 credentials
- `app/routers/platforms.py`：CRUD + POST /test（webhook 连通性测试）
- `app/settings/page.tsx`：平台列表 + 添加对话框（动态表单字段）
- 8 个测试通过（含加密验证 + round-trip 解密）

### Step 18：一键发布（2026-04-09）
- `app/publishers/`：BasePublisher + WebhookPublisher + CustomPublisher + TwitterPublisher + XiaohongshuPublisher（占位）
- `app/services/publish_service.py`：并发多平台发布 + PublishLog 记录
- `app/routers/publish.py`：POST /api/v1/publish
- 前端写页面：发布对话框（平台多选 + 状态反馈）
- 6 个测试通过（含成功/失败路径）

### Step 19：兴趣配置（2026-04-09）
- `app/schemas/preference.py` + `app/services/preference_service.py`
- `app/routers/preferences.py`：GET/PATCH /api/v1/preferences
- AI 服务集成：process_pending_summaries 用关键词计算 relevance_score
- `app/preferences/page.tsx`：关键词/话题管理 + 摘要语言设置
- 7 个测试通过

**总计：106 个测试全部通过**

## 待完成

- [ ] Step 20：端到端联调与 Docker 化
