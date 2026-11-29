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
```

`.env` 已被 git 忽略，不会提交到仓库。注册时系统发送 6 位验证码，5 分钟有效，60 秒内不可重复发送。

## 部署

### 方式一：本地直跑

```bash
# 前端构建（需 Node/npm）
cd web && npm install && npm run build && cd ..

# 后端（建议 Python 3.13 + 虚拟环境）
pip install -r api/requirements.txt
uvicorn api.main:application --host 0.0.0.0 --port 8000
```

未配置 `DATABASE_URL` 时默认使用本地 `data/wall.db`（SQLite），浏览器访问 `http://localhost:8000`。
若使用 PostgreSQL，先确保连接串可达，`init_db` 会按 `documents/spec/04-data-contract.sql` 自动建表。

### 方式二：Docker（推荐）

```bash
docker compose up --build
```

Compose 会同时启动 `postgres:16`（服务名 `db`）与应用容器，通过 `DATABASE_URL=postgresql+asyncpg://wall:wallpass@db:5432/wall` 连接；数据库数据在命名卷 `pg-data` 中。容器启动后访问 `http://localhost:8000`。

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

测试环境不依赖外部 PostgreSQL：未设置 `DATABASE_URL` 时自动使用 SQLite 兼容层。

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

阶段 0（工程骨架）、阶段 1（账号体系）、阶段 2（画布与贴纸）、阶段 3（实时与在线）、阶段 4（拓展功能）已完成并通过测试：前端 23 项、后端 45 项测试通过，`npm run build` 与 `docker compose config` 校验通过，Socket.IO 双客户端端到端冒烟通过（含断线重连、智能整理正负分列）。测试结构为 `unit/` + `integration/`。持久化已迁移至 PostgreSQL 16（测试保留 SQLite 兼容层）。

- 阶段 2：1920×1080 虚拟画布等比缩放、三模式工具栏（新增/拖动/点赞）、贴纸气泡编辑与字数校验、服务端权威校验（作者编辑/拖动、不可自赞）、拖动过程节流广播、点赞按接收者派生、全量快照 `wall:state` 与在线用户去重、客户端乐观更新与失败回滚。
- 阶段 3：在线用户 presence 广播与多标签去重、断线自动重连（socket.io reconnection）+ 重连后全量快照幂等回填、顶部连接状态提示、运行期 token 失效巡检（每 10 秒）并推送 `auth:expired` 跳登录页。
- 阶段 4：jieba + 情感词典（含否定/程度规则）自动着色（正绿/中灰/负红）、顶部情绪占比条 `MoodBar`（随评论实时更新）、按情绪聚类的智能整理（服务端 `organize.py` 计算三列网格坐标并持久化，`organize:auto` 触发 + `wall:reorganized` 广播，整理后仍可编辑拖动）。

GUI 交互入口在登录后画布。
