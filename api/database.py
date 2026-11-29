from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "wall.db"
SQL_PATH = ROOT / "documents" / "spec" / "04-data-contract.sql"

DB_PATH.parent.mkdir(parents=True, exist_ok=True)

engine = create_async_engine(
    f"sqlite+aiosqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},
)

AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


def _read_statements() -> list[str]:
    """从数据契约 SQL 读取并执行语句，保证规格是单一事实来源。"""
    sql = SQL_PATH.read_text(encoding="utf-8")
    lines = [line for line in sql.splitlines() if not line.strip().startswith("--")]
    return [stmt.strip() for stmt in "\n".join(lines).split(";") if stmt.strip()]


async def init_db() -> None:
    async with engine.begin() as conn:
        for statement in _read_statements():
            await conn.execute(text(statement))

        # 轻量迁移：旧数据库 users 表没有 email 字段
        columns = await conn.execute(text("PRAGMA table_info(users)"))
        column_names = {row[1] for row in columns}
        if "email" not in column_names:
            await conn.execute(
                text("ALTER TABLE users ADD COLUMN email TEXT NOT NULL DEFAULT ''")
            )
