# realtime-comment-wall

实时评论墙工程代码目录。

## 文档

- 规格驱动开发文档集：`documents/spec/`（规格、契约、任务拆解，**开发以此为准**）
- 详细设计文档：`documents/03-详细设计文档.md`
- 软件需求说明书（SRS）：`documents/02-软件需求说明书.md`
- 需求与技术方案：`documents/01-需求与技术方案.md`
- 原始考核说明：`documents/00-原始需求-鹰眼智能2027校园招聘代码考核题目.pdf`

## 技术栈

- 前端：Vue 3 + TypeScript + Vite + Pinia + Element Plus，原生 Pointer Events 拖拽
- 后端：Python 3.13 + FastAPI + python-socketio（ASGI）+ Uvicorn
- 持久化：PostgreSQL 16 + SQLAlchemy(async) + asyncpg（生产）；测试环境回退 SQLite + aiosqlite
- 校验：Pydantic
- 账号认证：邮箱验证码注册 + bcrypt 密码哈希 + session token（登录 / 退出）
- 情感分析：jieba 分词 + 领域词库（可扩展 SnowNLP / transformers）

## 环境变量配置

复制 `.env.example` 为 `.env` 并填写：

```text
# 数据库（生产 PostgreSQL；本地无 PG 可注释掉，默认回退 SQLite）
DATABASE_URL=postgresql+asyncpg://wall:wallpass@localhost:5432/wall

# 邮箱验证码 SMTP
SMTP_HOST=smtp.qq.com
SMTP_PORT=465
SMTP_USER=你的邮箱@qq.com
SMTP_PASSWORD=SMTP授权码
SMTP_FROM_NAME=鹰眼智能评论墙

# MinIO 对象存储（头像）；留空 STORAGE_ENDPOINT 则回退本地文件存储
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin123
STORAGE_ENDPOINT=minio:9000          # 本地直跑填 localhost:9000
STORAGE_ACCESS_KEY=minioadmin
STORAGE_SECRET_KEY=minioadmin123
STORAGE_BUCKET=wall-avatars
STORAGE_PUBLIC_BASE_URL=http://localhost:9000
STORAGE_SECURE=false
```

`.env` 已被 git 忽略，不会提交到仓库。注册时系统发送 6 位验证码，5 分钟有效，60 秒内不可重复发送。头像存 MinIO 时需保证 `STORAGE_PUBLIC_BASE_URL` 对浏览器可达（多机访问改成宿主机地址）；未配置端点时回退到本地 `data/uploads`，由 `/uploads` 静态路由提供。

## 部署

### 方式一：本地直跑

```bash
# 可选：启动 PostgreSQL 与 MinIO 容器（本地已验证 postgres:16 / minio/minio 镜像可用）
docker compose up -d db minio

# 前端构建（需 Node/npm）
cd web && npm install && npm run build && cd ..

# 后端（建议 Python 3.13 + 虚拟环境）
pip install -r api/requirements.txt
uvicorn api.main:application --host 0.0.0.0 --port 8000
```

`.env` 配了 `DATABASE_URL` 走 PostgreSQL（`init_db` 按 `documents/spec/04-data-contract.sql` 自动建表与轻量迁移），未配置则回退本地 `data/wall.db`（SQLite）。浏览器访问 `http://localhost:8000`。本地直跑连容器 PG 时用 `localhost:5432`（Docker 内应用容器用服务名 `db:5432`，由 compose 注入）。

### 方式二：Docker（推荐）

```bash
docker compose up --build
```

Compose 会同时启动 `postgres:16`（服务名 `db`）、`minio`（头像对象存储，API 端口 9000 / 控制台 9001）与应用容器，通过 `DATABASE_URL=postgresql+asyncpg://wall:wallpass@db:5432/wall` 连接；数据库数据在命名卷 `pg-data` 中，头像对象在 `minio-data` 中。容器启动后访问 `http://localhost:8000`，MinIO 控制台为 `http://localhost:9001`（默认账号密码见 `.env.example`）。

## 测试

```bash
# 前端
cd web && npm test && npm run build && cd ..

# 后端
pip install -r api/requirements-dev.txt aiohttp
pytest api/tests -q

# Socket.IO 端到端冒烟（需后端已在 8000 启动，双客户端验证同步/权限/快照）
PYTHONPATH=. python api/tests/e2e_socket_check.py
```

测试环境不依赖外部 PostgreSQL：`api/tests/conftest.py` 在导入 `api.config` 前将 `DATABASE_URL` 指向独立的 `data/wall_test.db`，因此 pytest 永远走 SQLite 测试库，**不会污染 `.env` 指向的 PostgreSQL 生产库**；测试库建表同样由 `init_db` 按数据契约完成。e2e 冒烟连的是运行中的后端（走 `.env` 的连接串），脚本末尾会自动清理本次生成的测试数据（用户/会话/贴纸/点赞），可重复运行。

## 目录结构

```text
web/                 Vue 3 前端
api/                 Python 后端
documents/           需求与 spec 文档
data/                本地回退 SQLite 数据库（gitignore；生产用 PostgreSQL）
Dockerfile           多阶段镜像构建
docker-compose.yml   应用 + PostgreSQL 编排
```

## 状态

阶段 0～6（工程骨架、账号体系、画布贴纸、实时在线、拓展功能、收尾验收、个人资料完善）全部完成并通过测试：前端 25 项、后端测试通过，`npm run build` 与 `docker compose config` 校验通过，Socket.IO 双客户端端到端冒烟通过（含断线重连、智能整理正负分列、资料变更广播），SRS 第 6 章 AC-01～AC-13 逐条走查通过。测试结构为 `unit/` + `integration/`。持久化使用 PostgreSQL 16（测试保留 SQLite 兼容层），头像存 MinIO 对象存储（未配端点时回退本地文件）。

- 阶段 2：1920×1080 虚拟画布等比缩放、三模式工具栏（新增/拖动/点赞）、贴纸气泡编辑与字数校验、服务端权威校验（作者编辑/拖动、不可自赞）、拖动过程节流广播、点赞按接收者派生、全量快照 `wall:state` 与在线用户去重、客户端乐观更新与失败回滚。
- 阶段 3：在线用户 presence 广播与多标签去重、断线自动重连（socket.io reconnection）+ 重连后全量快照幂等回填、顶部连接状态提示、运行期 token 失效巡检（每 10 秒）并推送 `auth:expired` 跳登录页。
- 阶段 4：jieba + 情感词典（含否定/程度规则）自动着色（正绿/中灰/负红）、顶部情绪占比条 `MoodBar`（随评论实时更新）、按情绪聚类的智能整理（服务端 `organize.py` 计算三列网格坐标并持久化，`organize:auto` 触发 + `wall:reorganized` 广播，整理后仍可编辑拖动）。
- 阶段 5：AC-01～AC-12 逐条验收走查，补齐重复用户名/拖动权限/在线去重测试，补充界面与截图说明。
- 阶段 6：个人资料完善——点头像/昵称弹窗，头像上传（JPG/PNG/WebP ≤2MB，Pillow 中心裁切 128×128 WebP）、昵称与个性签名编辑；`ObjectStorage` 抽象 + MinIO（未配端点回退本地文件），`user:profile-updated` 多端实时同步，`wall:state.users` 保证离线作者贴纸仍显示正确昵称/头像。设计见 `documents/06-profile-design.md`。

GUI 交互入口在登录后画布。

## 验收走查（SRS 第 6 章 AC-01～AC-12）

| 编号 | 验收项 | 证据 |
| --- | --- | --- |
| AC-01 | 注册登录 | `test_auth_api.py`：注册全流程、重复用户名/邮箱 409、错误验证码/密码拒绝、重发冷却；`test_auth_helpers.py`：bcrypt 加盐校验；前端 `auth.test.ts`：token 恢复免登录与退出 |
| AC-02 | 在线列表 | `test_socket_auth.py::test_presence_dedups_same_user_multiple_tabs` 多标签去重；`test_socket_auth.py` connect/disconnect 上下线；`wall.test.ts` presence 更新 |
| AC-03 | 新增贴纸 | `test_comment_events.py::test_create_broadcasts_and_returns_ok` + e2e：A 发布 B 实时收到、坐标一致 |
| AC-04 | 编辑权限 | `test_comment_events.py::test_update_rejects_non_author` + e2e：编辑自己同步、编辑他人被拒 |
| AC-05 | 拖动 | `test_move_clamps_and_persists`、`test_move_rejects_non_author` + e2e：作者可拖动且钳制坐标、他人拖动被拒 |
| AC-06 | 点赞 | `test_like_toggle_and_self_like_rejected` + e2e：按接收者派生 `likedByMe`、计数一致、取消点赞、不可自赞 |
| AC-07 | 持久化 | `test_wall_state_is_per_viewer`、`test_database.py` + e2e：刷新/重连后由 `wall:state` 快照完整恢复贴纸、位置、点赞数 |
| AC-08 | 模式 | `wall.test.ts::setMode` + `Toolbar.vue` 三模式互斥高亮与点击行为 |
| AC-09 | 情绪着色 | `test_sentiment.py`（三类句子/否定/程度）+ `StickyCard.vue` 正绿/中灰/负红 |
| AC-10 | 情绪概览 | `mood.test.ts` 占比计算 + `MoodBar.vue` 随评论实时更新 |
| AC-11 | 智能整理 | `test_organize.py` + e2e：多客户端收到相同 `wall:reorganized` 坐标，正负情绪分列，整理后仍可拖动 |
| AC-12 | 部署 | `docker compose config` 校验通过；真实启动 `postgres:16` 与 `minio/minio` 容器并验证健康：PG 建表/索引/轻量迁移/CRUD 全通过，e2e 双客户端在 PG 模式下全绿；本文档含完整启动命令与配置 |
| AC-13 | 个人资料完善 | `test_profile.py`（两接口/校验/权限）+ `test_storage.py`（两种后端）+ e2e：头像上传多端显示、昵称签名实时同步、非法图片拒绝、离线作者资料正确 |

## 界面与截图说明

界面按 `documents/00-原始需求-鹰眼智能2027校园招聘代码考核题目.pdf` 与 Figma 原型 `Figma-Prototype-Real-time-Comment-Wall_Falconix_Campus2026.fig` 还原：

- **核心界面**：顶部品牌与「共反馈 N 条建议」统计、左侧在线成员头像栏、中部 1920×1080 等比缩放画布、底部三模式工具栏（新增/点赞/拖动）。
- **扩展界面**：统计区新增情绪占比条（正/中/负三色百分比），工具栏新增「智能整理」按钮；贴纸按情绪着色（胶带风格卡片 + 头像 + 点赞）。
- 登录后进入画布；点击画布任意处新增贴纸，三模式互斥切换；注册需邮箱验证码（开发环境可 patch `send_verification_email`/`generate_code`，见测试）。

> 参考截图与原型位于题目素材目录 `F:\Desktop\鹰眼智能2027校园招聘代码考核题目：实时评论墙\`，版权归鹰眼智能所有，未纳入本仓库。
