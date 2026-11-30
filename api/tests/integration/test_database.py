import asyncio

from sqlalchemy import text

from api.database import engine, init_db, is_sqlite_url


def test_init_db_creates_contract_tables() -> None:
    asyncio.run(init_db())

    async def table_names() -> set[str]:
        async with engine.connect() as conn:
            if is_sqlite_url(str(engine.url)):
                rows = await conn.execute(
                    text("SELECT name FROM sqlite_master WHERE type='table'")
                )
            else:
                rows = await conn.execute(
                    text(
                        "SELECT table_name FROM information_schema.tables "
                        "WHERE table_schema='public'"
                    )
                )
            return {row[0] for row in rows}

    names = asyncio.run(table_names())
    assert {"users", "sessions", "comments", "likes"}.issubset(names)
