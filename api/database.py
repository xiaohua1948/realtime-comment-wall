from pathlib import Path

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from api.config import DATABASE_URL

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "wall.db"
SQL_PATH = ROOT / "documents" / "spec" / "04-data-contract.sql"

DB_PATH.parent.mkdir(parents=True, exist_ok=True)

def is_sqlite_url(url: str) -> bool:
    """按连接串判断数据库方言。"""
    return make_url(url).get_backend_name() == "sqlite"


# 按方言创建引擎：SQLite 需要 check_same_thread=False；PostgreSQL 由 asyncpg 驱动
_is_sqlite = is_sqlite_url(DATABASE_URL)

_engine_options: dict = {}
if _is_sqlite:
    _engine_options["connect_args"] = {"check_same_thread": False}

engine = create_async_engine(DATABASE_URL, **_engine_options)

AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


def _read_statements() -> list[str]:
    """从数据契约 SQL 读取并执行语句，保证规格是单一事实来源。"""
    sql = SQL_PATH.read_text(encoding="utf-8")
    lines = [line for line in sql.splitlines() if not line.strip().startswith("--")]
    return [stmt.strip() for stmt in "\n".join(lines).split(";") if stmt.strip()]


async def _existing_user_columns(conn) -> set[str]:
    """方言感知地读取 users 表已有列。"""
    if _is_sqlite:
        result = await conn.execute(text("PRAGMA table_info(users)"))
        return {row[1] for row in result}
    result = await conn.execute(
        text(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = current_schema() AND table_name = 'users'"
        )
    )
    return {row[0] for row in result}


async def init_db() -> None:
    # WAL 属于 SQLite 连接级设置，需在普通连接上执行（不进事务）
    if _is_sqlite:
        async with engine.connect() as conn:
            await conn.execute(text("PRAGMA journal_mode=WAL"))
            await conn.commit()

    async with engine.begin() as conn:
        if _is_sqlite:
            await conn.execute(text("PRAGMA foreign_keys=ON"))

        # 规格是单一事实来源：按数据契约建表
        for statement in _read_statements():
            await conn.execute(text(statement))

        # 轻量迁移：旧数据库 users 表缺少的列按需补齐（双方言兼容）
        columns = await _existing_user_columns(conn)
        for column, ddl in (
            ("email", "ALTER TABLE users ADD COLUMN email TEXT NOT NULL DEFAULT ''"),
            ("avatar_url", "ALTER TABLE users ADD COLUMN avatar_url TEXT NOT NULL DEFAULT ''"),
            ("bio", "ALTER TABLE users ADD COLUMN bio TEXT NOT NULL DEFAULT ''"),
        ):
            if column not in columns:
                await conn.execute(text(ddl))
