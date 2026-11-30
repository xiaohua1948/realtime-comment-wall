-- 数据库结构契约（PostgreSQL 16，兼容 SQLite 测试）
-- 生产连接串：postgresql+asyncpg://wall:wallpass@localhost:5432/wall
-- 测试连接串：sqlite+aiosqlite:///./data/test.db
-- 方言相关设置（WAL / foreign_keys）由 api/database.py 按方言处理。

CREATE TABLE IF NOT EXISTS users (
  id            TEXT PRIMARY KEY,
  username      TEXT NOT NULL UNIQUE,
  email         TEXT NOT NULL DEFAULT '',
  password_hash TEXT NOT NULL,
  nickname      TEXT NOT NULL,
  color         TEXT NOT NULL,
  avatar_url    TEXT NOT NULL DEFAULT '',
  bio           TEXT NOT NULL DEFAULT '',
  created_at    INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS email_codes (
  email         TEXT PRIMARY KEY,
  username      TEXT NOT NULL,
  nickname      TEXT NOT NULL,
  password_hash TEXT NOT NULL,
  code_hash     TEXT NOT NULL,
  expires_at    INTEGER NOT NULL,
  attempts      INTEGER NOT NULL DEFAULT 0,
  sent_at       INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
  token       TEXT PRIMARY KEY,
  user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at  INTEGER NOT NULL,
  expires_at  INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS comments (
  id          TEXT PRIMARY KEY,
  author_id   TEXT NOT NULL REFERENCES users(id),
  content     TEXT NOT NULL CHECK (length(content) <= 200),
  x           REAL NOT NULL CHECK (x >= 0 AND x <= 1920),
  y           REAL NOT NULL CHECK (y >= 0 AND y <= 1080),
  mood        TEXT NOT NULL CHECK (mood IN ('positive','neutral','negative')),
  created_at  INTEGER NOT NULL,
  updated_at  INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS likes (
  comment_id  TEXT NOT NULL REFERENCES comments(id) ON DELETE CASCADE,
  user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at  INTEGER NOT NULL,
  PRIMARY KEY (comment_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_comments_author ON comments(author_id);
CREATE INDEX IF NOT EXISTS idx_likes_comment ON likes(comment_id);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
