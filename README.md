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
- 持久化：SQLite + SQLAlchemy(async) + aiosqlite（WAL）
- 校验：Pydantic
- 账号认证：邮箱验证码注册 + bcrypt 密码哈希 + session token（登录 / 退出）
- 情感分析：jieba 分词 + 领域词库（可扩展 SnowNLP / transformers）

## 邮箱配置

复制 `.env.example` 为 `.env` 并填写 QQ 邮箱 SMTP 授权码：

```text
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

浏览器访问 `http://localhost:8000`。

### 方式二：Docker（推荐）

```bash
docker compose up --build
```

容器启动后访问 `http://localhost:8000`，SQLite 数据保存在命名卷 `wall-data` 中。

## 测试

```bash
# 前端
cd web && npm test && npm run build && cd ..

# 后端
pip install -r api/requirements-dev.txt
pytest api/tests -q
```

## 目录结构

```text
web/                 Vue 3 前端
api/                 Python 后端
documents/           需求与 spec 文档
data/                运行时 SQLite 数据库（gitignore）
Dockerfile           多阶段镜像构建
docker-compose.yml   容器编排
```

## 状态

阶段 0（工程骨架）与阶段 1（账号体系）已完成并通过测试：前端 6 项、后端 13 项测试全部通过，`npm run build` 与 `docker compose config` 校验通过。测试结构为 `unit/` + `integration/`。
