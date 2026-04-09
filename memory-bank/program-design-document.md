# GatherCast — 程序设计文档 v1.0

> 一站式信息聚合与内容分发平台：高效获取各信息源有效数据，同时将文章高效推送至各个平台。

---

## 一、核心目标

1. **信息聚合（Pull）**：从多类信息源自动拉取内容，按用户关注的账号/领域筛选，AI 摘要提炼，支持原文详情查看与搜索。
2. **内容分发（Push）**：将用户撰写（AI 辅助）的文章一键推送到多个目标平台。

---

## 二、用户场景

- **场景 A**：用户每天打开 GatherCast，看到按兴趣聚合的信息流，每条带 AI 摘要，点击可查看原文。
- **场景 B**：用户在搜索框输入关键词，检索历史抓取内容。
- **场景 C**：用户在编辑器写文章，AI 实时辅助润色/建议，完成后选择目标平台一键分发。

---

## 三、功能模块

### 3.1 信息源管理（Source Manager）
- 用户可添加/编辑/删除信息源
- 支持的源类型（优先级顺序）：
  - RSS / Atom Feed（覆盖大多数博客、新闻站）✅ MVP
  - 自定义 HTTP 爬取（用户提供 URL + CSS Selector）✅ MVP
  - 小红书（cookie 模拟，无官方 API）✅ MVP
  - Twitter/X（via API 或第三方）后期
  - Telegram 频道 后期
  - YouTube 频道（视频标题+描述）后期
  - Reddit 子版块 后期
  - 微博 / 微信公众号（受限，优先 RSS 桥接）后期
- 每个源可标记：所属领域标签（如"AI"、"投资"、"科技"）

### 3.2 内容抓取引擎（Content Fetcher）
- 后台定时任务，按源配置的频率拉取新内容
- 统一内容格式（标题、正文摘要、原文链接、来源、时间、图片）
- 去重（基于 URL hash）
- 失败自动重试 + 错误日志

### 3.3 AI 处理器（AI Processor）
- 对每条内容生成：
  - 3~5 句中文摘要
  - 关键词标签
  - 相关度评分（基于用户兴趣领域）
- 批量处理，控制 API 调用成本

### 3.4 内容存储与检索（Content Store + Search）
- 存储所有抓取内容及 AI 处理结果
- 全文搜索：标题 + 正文 + 摘要
- 过滤维度：来源、时间范围、领域标签、已读/未读

### 3.5 信息流展示（Feed UI）
- 主界面：按时间倒序的信息流
- 每条卡片显示：来源、时间、AI 摘要、原文链接
- 点击卡片展开：查看原文详情（内嵌或跳转）
- 侧栏：按来源/标签分类筛选

### 3.6 AI 写作助手（Writing Assistant）
- Markdown 编辑器
- 功能：润色、扩写、缩写、改变语气、续写
- 可将信息流中的内容引用为素材
- 版本历史（本地保存草稿）

### 3.7 发布管理（Publisher）
- 用户可配置目标发布平台（OAuth 授权或 API Key）
- 支持平台（优先级顺序）：
  - Twitter/X ✅ MVP
  - 自定义 Webhook（发给任意支持 HTTP POST 的平台）✅ MVP
  - 小红书（cookie 模拟）✅ MVP
  - 自定义平台（用户配置 URL + headers + body 模板，无需改代码）✅ MVP
  - 微信公众号 后期
  - 知乎 后期
  - Medium 后期
  - Substack 后期
  - LinkedIn 后期
- 发布状态跟踪（草稿/已发布/失败）

---

## 四、技术架构

### 4.1 技术栈

| 层次 | 技术 | 选择理由 |
|------|------|----------|
| 后端 API | Python + FastAPI | 异步友好、爬虫生态完善、AI SDK 齐全 |
| 后台任务 | APScheduler（轻量）→ 后期可迁移 Celery | 自用阶段无需重型队列 |
| 数据库 | PostgreSQL | 关系型、支持全文检索、便于 SaaS 扩展 |
| 缓存 | Redis | 去重 bloomfilter、API 限速、会话 |
| AI 模型 | Claude API（claude-sonnet-4-6） | 摘要生成、写作助手 |
| 前端 | Next.js + TailwindCSS | React 生态、SSR、UI 快速成型 |
| 数据库 ORM | SQLAlchemy + Alembic | 迁移管理 |
| 容器化 | Docker Compose | 本地一键启动所有服务 |

### 4.2 系统架构图（文字版）

```
用户浏览器 (Next.js)
        │
        ▼
   FastAPI 后端
   ├── /api/sources    ← 信息源 CRUD
   ├── /api/feed       ← 信息流查询
   ├── /api/search     ← 全文搜索
   ├── /api/articles   ← 文章草稿管理
   ├── /api/publish    ← 推送到平台
   └── /api/ai         ← 写作助手
        │
        ├── PostgreSQL（内容存储）
        ├── Redis（缓存/去重）
        └── APScheduler（定时抓取）
                │
                ▼
         各信息源（RSS/API/爬虫）
```

---

## 五、数据模型（核心表）

| 表名 | 核心字段 |
|------|----------|
| `sources` | id, name, type, url, tags, fetch_interval, enabled |
| `items` | id, source_id, title, content, url, url_hash, published_at, ai_summary, ai_tags, relevance_score, is_read |
| `articles` | id, title, content_md, status, created_at, updated_at |
| `publish_targets` | id, name, platform, credentials_encrypted, enabled |
| `publish_logs` | id, article_id, target_id, status, published_at, error_msg |
| `user_interests` | id, tag, weight |

---

## 六、MVP 范围（第一版）

聚焦以下功能，其余后续迭代：

1. RSS 源添加与定时抓取
2. AI 摘要生成（Claude API）
3. 信息流展示 + 全文搜索
4. Markdown 编辑器 + AI 写作助手
5. 发布到 1~2 个平台（Webhook + Twitter/X）

不在 MVP 范围内：
- 微博/微信公众号抓取（API 限制多）
- 多用户/SaaS 功能
- 移动端适配

---

## 七、非功能性要求

- 自用场景：单机 Docker Compose 即可运行
- API Key 等凭证加密存储（不明文写入数据库）
- 抓取遵守 robots.txt 和频率限制，避免被封
- 前端响应流畅（信息流分页加载，搜索 < 500ms）
