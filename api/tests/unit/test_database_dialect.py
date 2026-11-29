from sqlalchemy.engine import make_url

from api.database import _read_statements, is_sqlite_url


def test_is_sqlite_url_recognizes_both_dialects() -> None:
    assert is_sqlite_url("sqlite+aiosqlite:///./data/wall.db") is True
    assert is_sqlite_url("postgresql+asyncpg://wall:wallpass@localhost:5432/wall") is False


def test_postgres_url_resolves_asyncpg_driver() -> None:
    url = make_url("postgresql+asyncpg://wall:wallpass@localhost:5432/wall")
    assert url.get_backend_name() == "postgresql"
    assert url.get_driver_name() == "asyncpg"


def test_data_contract_is_dialect_neutral() -> None:
    statements = _read_statements()
    joined = "\n".join(statements).upper()

    # 契约 SQL 不含 SQLite 专有语法（PRAGMA / AUTOINCREMENT）
    assert "PRAGMA" not in joined
    assert "AUTOINCREMENT" not in joined

    # 五张表都使用 IF NOT EXISTS，兼容 PostgreSQL 与 SQLite
    for table in ("USERS", "EMAIL_CODES", "SESSIONS", "COMMENTS", "LIKES"):
        assert f"CREATE TABLE IF NOT EXISTS {table}" in joined
