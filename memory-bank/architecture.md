# GatherCast — 架构文档

> 每完成一个模块，在此更新对应文件的作用说明。

---

## 目录结构（目标状态）

```
GatherCast/
├── backend/
│   ├── app/
│   │   ├── routers/
│   │   │   ├── sources.py        # 信息源 CRUD 路由
│   │   │   ├── feed.py           # 信息流查询路由
│   │   │   ├── search.py         # 全文搜索路由
│   │   │   ├── posts.py          # 文章草稿 CRUD 路由
│   │   │   ├── publish.py        # 发布路由
│   │   │   ├── platforms.py      # 发布平台配置路由
│   │   │   ├── ai.py             # AI 写作助手路由
│   │   │   └── preferences.py    # 用户偏好路由
│   │   ├── services/
│   │   │   ├── source_service.py     # 信息源业务逻辑
│   │   │   ├── fetcher_service.py    # 抓取+去重+存储
│   │   │   ├── feed_service.py       # 信息流查询逻辑
│   │   │   ├── search_service.py     # 全文搜索逻辑
│   │   │   ├── ai_service.py         # Claude API 摘要+助手
│   │   │   ├── publish_service.py    # 多平台发布协调
│   │   │   └── platform_service.py   # 平台配置管理
│   │   ├── models/
│   │   │   ├── source.py         # SQLAlchemy Source 模型
│   │   │   ├── item.py           # SQLAlchemy Item 模型（抓取内容）
│   │   │   ├── post.py           # SQLAlchemy Post 模型（用户文章）
│   │   │   ├── platform.py       # SQLAlchemy Platform 模型
│   │   │   ├── publish_log.py    # SQLAlchemy PublishLog 模型
│   │   │   └── user_preference.py # SQLAlchemy UserPreference 模型
│   │   ├── schemas/
│   │   │   ├── source.py         # Source 请求/响应 schema
│   │   │   ├── item.py           # Item 响应 schema
│   │   │   ├── post.py           # Post 请求/响应 schema
│   │   │   ├── platform.py       # Platform schema
│   │   │   └── common.py         # 通用 BaseResponse, Pagination
│   │   ├── connectors/
│   │   │   ├── rss_connector.py          # RSS/Atom 抓取（fastfeedparser + trafilatura，Semaphore 限并发 5）
│   │   │   ├── webpage_connector.py      # 自定义 URL 抓取（httpx + trafilatura）
│   │   │   └── xiaohongshu_connector.py  # 小红书笔记抓取（httpx + cookie，无官方 API）
│   │   ├── publishers/
│   │   │   ├── base_publisher.py         # 抽象基类 BasePublisher
│   │   │   ├── webhook_publisher.py      # HTTP POST 发布
│   │   │   ├── twitter_publisher.py      # tweepy 发布
│   │   │   ├── xiaohongshu_publisher.py  # 小红书发布（cookie 模拟）
│   │   │   └── custom_publisher.py       # 自定义平台（URL + headers + body 模板）
│   │   └── core/
│   │       ├── config.py         # Pydantic BaseSettings，加载 .env
│   │       ├── database.py       # SQLAlchemy 异步 engine + session
│   │       ├── scheduler.py      # APScheduler 定时任务
│   │       ├── security.py       # Fernet 加密/解密凭证
│   │       └── redis.py          # Redis 客户端
│   ├── alembic/                  # 数据库迁移文件
│   ├── tests/                    # pytest 测试
│   ├── pyproject.toml            # uv 依赖管理
│   └── Dockerfile
├── frontend/
│   ├── app/
│   │   ├── page.tsx              # 首页（重定向到 /feed）
│   │   ├── feed/page.tsx         # 信息流主页
│   │   ├── search/page.tsx       # 全文搜索页
│   │   ├── sources/page.tsx      # 信息源管理页
│   │   ├── write/page.tsx        # Markdown 编辑器
│   │   ├── publish/page.tsx      # 发布记录页
│   │   └── settings/page.tsx     # 设置页（平台配置+偏好）
│   ├── components/               # 可复用 UI 组件
│   ├── hooks/                    # 自定义 React hooks
│   ├── lib/
│   │   └── api.ts                # axios 实例 + API 调用函数
│   ├── store/                    # Zustand 状态
│   └── Dockerfile
├── memory-bank/                  # AI Agent 记忆库
├── docker-compose.yml
├── .env.example
├── CLAUDE.md                     # Agent 代码生成规则
├── tech-stack.md
├── program-design-document.md
└── implementation-plan.md
```

---

## 数据库 Schema

见 `program-design-document.md` 第五章。

核心关系：
- Item → Source（多对一）
- PublishLog → Post + Platform（多对一）
- 全文搜索：Item 表上的 `tsvector` 索引

---

## 关键设计决策

| 决策 | 选择 | 原因 |
|------|------|------|
| 调度方式 | APScheduler（in-process）| 自用场景，无需独立进程 |
| 全文搜索 | PostgreSQL pg_trgm（ILIKE + GIN 索引）| 支持中文，无需额外服务，Docker 镜像无改动 |
| 去重 | Redis SET + url_hash | 内存操作，毫秒级 |
| 凭证加密 | Fernet 对称加密 | 简单可靠，单用户场景够用 |
| AI 摘要模型 | claude-haiku-4-5 | 控制成本，摘要任务无需 Sonnet |
| 写作助手模型 | claude-sonnet-4-6 | 写作质量要求高 |
| RSS 正文抓取 | 预抓取（Semaphore 限并发 5）| AI 摘要质量更好；先写 RSS description 保证立即可用 |
| 摘要等待展示 | 显示 RSS description + "AI 处理中" badge | 体验流畅，不阻塞展示 |
| 认证 | 无（本地 localhost）| 自用工具，不暴露公网 |
| 发布平台扩展 | BasePublisher 抽象类 + custom 类型 | 用户可配置任意 HTTP 端点，无需改代码 |
| 小红书 | cookie 模拟（无官方 API）| 小红书无开放 API，cookie 方案是唯一可行路径 |
