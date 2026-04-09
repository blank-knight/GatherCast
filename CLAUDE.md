# GatherCast — Agent 代码生成规则

---

## ⚠️ ALWAYS（每次生成代码前强制执行）

1. 写任何代码前，必须完整阅读 `memory-bank/program-design-document.md`
2. 写任何代码前，必须完整阅读 `memory-bank/architecture.md`（含完整模块结构和数据库 schema）
3. 生成代码前，先用生成器 G 根据当前任务意图生成初始提示词，再用优化器 O 按预设标准 Ω 优化提示词，最后让元生成器 M 根据优化结果更新生成器 G 的规则到 `memory-bank/g-updated-rules.md`
4. 对于每次重新生成的提示词 P，将其内容更新到 `memory-bank/p-history.md`
5. 每完成一个重大功能或里程碑后，必须更新 `memory-bank/architecture.md` 和 `memory-bank/progress.md`

---

## 模块化规则（强制）

- **禁止单体巨文件（monolith）**：任何单个文件不得超过 300 行
- 每个功能模块独立文件，按职责拆分（router / service / model / schema 分离）
- 后端目录结构严格遵循：
  ```
  backend/
    app/
      routers/        # FastAPI 路由（每个资源一个文件）
      services/       # 业务逻辑（每个服务一个文件）
      models/         # SQLAlchemy ORM 模型
      schemas/        # Pydantic 请求/响应 schema
      connectors/     # 各信息源抓取连接器（每个平台一个文件）
      publishers/     # 各发布平台适配器（每个平台一个文件）
      core/           # 配置、数据库连接、依赖注入
  ```
- 前端目录结构：
  ```
  frontend/
    app/              # Next.js App Router 页面
    components/       # 可复用 UI 组件
    hooks/            # 自定义 React hooks
    lib/              # API 调用、工具函数
    store/            # Zustand 状态
  ```

---

## 技术栈规则

### 后端
- 框架：FastAPI + Pydantic v2 + SQLAlchemy 2.0（异步）
- 数据库：PostgreSQL 16（全文搜索用 tsvector，禁止引入 Elasticsearch）
- 缓存/去重：Redis（URL 去重用 SET，限速用 INCR）
- 调度：APScheduler（禁止引入 Celery）
- 包管理：uv（禁止使用 pip）
- RSS 解析：fastfeedparser
- 正文提取：trafilatura
- HTTP 客户端：httpx（异步）
- AI：anthropic SDK（Claude API）
- 日志：loguru

### 前端
- 框架：Next.js 14 App Router + TypeScript
- 样式：TailwindCSS + shadcn/ui
- 数据获取：SWR
- 状态管理：Zustand
- Markdown 编辑器：@uiw/react-md-editor（dynamic import，禁用 SSR）

### 基础设施
- 本地运行：Docker Compose（api + web + db + redis）
- 环境变量：.env 文件，用 python-dotenv 加载

---

## API 设计规则

- RESTful 风格，版本前缀：`/api/v1/`
- 所有接口返回统一结构：`{ data, error, meta }`
- 分页统一使用 `?page=1&size=20`
- 异步端点优先（`async def`）

---

## 安全规则

- 平台 API Key 使用 Fernet 对称加密存储，禁止明文入库
- 所有外部输入经 Pydantic schema 验证
- 数据库查询使用参数化，禁止字符串拼接 SQL

---

## 测试规则

- 每个 service 层函数必须有对应单元测试
- 使用 pytest + httpx 的 AsyncClient 测试 API
- 每完成一步 implementation-plan 中的任务，必须先跑测试通过再继续

---

## 禁止行为

- 禁止使用 `import *`
- 禁止在 router 层写业务逻辑（逻辑放 service 层）
- 禁止硬编码 URL、密钥、配置项（统一放 core/config.py）
- 禁止一次性提交未经测试的大量代码
- 禁止引入 tech-stack.md 中"不引入"列表里的库
