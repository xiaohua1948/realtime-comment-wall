import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# 数据库：默认本地 SQLite（便于开发与测试），生产由 .env / 环境变量注入 PostgreSQL 连接串
DEFAULT_DATABASE_URL = f"sqlite+aiosqlite:///{ROOT / 'data' / 'wall.db'}"
DATABASE_URL = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.qq.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "实时评论墙")

# 对象存储：留空 STORAGE_ENDPOINT 时回退为本地文件存储（便于无 MinIO 的开发/测试）
STORAGE_ENDPOINT = os.getenv("STORAGE_ENDPOINT", "")
STORAGE_ACCESS_KEY = os.getenv("STORAGE_ACCESS_KEY", "minioadmin")
STORAGE_SECRET_KEY = os.getenv("STORAGE_SECRET_KEY", "minioadmin")
STORAGE_BUCKET = os.getenv("STORAGE_BUCKET", "wall-avatars")
STORAGE_PUBLIC_BASE_URL = os.getenv("STORAGE_PUBLIC_BASE_URL", "")
STORAGE_SECURE = os.getenv("STORAGE_SECURE", "false").lower() in {"1", "true", "yes"}

# 本地兜底：头像写到 data/uploads，由 /uploads 静态路由对外提供
UPLOAD_DIR = ROOT / "data" / "uploads"
