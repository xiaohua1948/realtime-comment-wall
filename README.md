# realtime-comment-wall

实时评论墙工程代码目录。

## 文档

- 需求与技术方案：`documents/01-需求与技术方案.md`
- 原始考核说明：`documents/00-原始需求-鹰眼智能2027校园招聘代码考核题目.pdf`

## 技术栈

- 前端：Vue 3 + TypeScript + Vite + Pinia，原生 Pointer Events 拖拽
- 后端：Python 3.13 + FastAPI + python-socketio（ASGI）+ Uvicorn
- 持久化：SQLite + SQLAlchemy(async) + aiosqlite（WAL）
- 校验：Pydantic
- 情感分析：jieba 分词 + 领域词库（可扩展 SnowNLP / transformers）

## 目录结构

```text
web/           Vue 3 前端
api/           Python 后端
documents/     需求与 spec 文档
data/          运行时 SQLite 数据库（gitignore）
```

## 状态

工程骨架待搭建，核心功能待实现。
