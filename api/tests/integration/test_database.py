import asyncio
import sqlite3

from api.database import DB_PATH, init_db


def test_init_db_creates_contract_tables() -> None:
    asyncio.run(init_db())

    connection = sqlite3.connect(DB_PATH)
    try:
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    finally:
        connection.close()

    names = {row[0] for row in rows}
    assert {"users", "sessions", "comments", "likes"}.issubset(names)
