"""智能整理是临时视图：compute_organized_layout 只算坐标，不落库。"""

import asyncio
import time
import uuid

from sqlalchemy import text

from api.database import AsyncSessionLocal
from api.organize import compute_organized_layout
from api.models import User


def test_organized_layout_does_not_persist_coordinates() -> None:
    uid = uuid.uuid4().hex
    cid = uuid.uuid4().hex

    async def setup() -> None:
        async with AsyncSessionLocal() as db:
            db.add(User(
                id=uid, username=f"op_{uid[:8]}", email="op@e.com", password_hash="x",
                nickname="OP", color="#fff", created_at=int(time.time()),
            ))
            await db.commit()
            await db.execute(text(
                "INSERT INTO comments (id,author_id,content,x,y,mood,created_at,updated_at) "
                "VALUES (:id,:a,'整理测试',1,2,'positive',0,0)"
            ), {"id": cid, "a": uid})
            await db.commit()

    async def verify() -> None:
        async with AsyncSessionLocal() as db:
            moved = await compute_organized_layout()
            row = (await db.execute(
                text("SELECT x, y FROM comments WHERE id=:id"), {"id": cid}
            )).one()
            # 返回的整理坐标不等于数据库原始坐标(1,2)
            assert any(m["id"] == cid and (m["x"], m["y"]) != (1, 2) for m in moved)
            # 数据库里仍是原始坐标 —— 刷新后恢复原布局的关键
            assert (float(row[0]), float(row[1])) == (1.0, 2.0)

    async def cleanup() -> None:
        async with AsyncSessionLocal() as db:
            await db.execute(text("DELETE FROM comments WHERE id=:id"), {"id": cid})
            await db.execute(text("DELETE FROM users WHERE id=:id"), {"id": uid})
            await db.commit()

    asyncio.run(setup())
    try:
        asyncio.run(verify())
    finally:
        asyncio.run(cleanup())
