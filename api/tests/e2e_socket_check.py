"""端到端冒烟：真实 Socket.IO 双客户端验证阶段 2 事件同步。

运行：python api/tests/e2e_socket_check.py（需后端已在 8000 启动）
"""

import asyncio
import secrets
import time
import uuid

import socketio
from sqlalchemy import select

from api.auth import hash_password
from api.database import AsyncSessionLocal
from api.models import Session, User

URL = "http://127.0.0.1:8000"


async def make_user(name: str) -> tuple[str, str]:
    uid = uuid.uuid4().hex
    token = secrets.token_urlsafe(24)
    async with AsyncSessionLocal() as db:
        db.add(User(
            id=uid, username=f"{name}_{uid[:6]}", email=f"{uid[:6]}@example.com",
            password_hash=hash_password("secret123"), nickname=name,
            color="hsl(210 65% 55%)", created_at=int(time.time()),
        ))
        db.add(Session(token=token, user_id=uid, created_at=int(time.time()),
                       expires_at=int(time.time()) + 3600))
        await db.commit()
    return uid, token


async def client(token: str) -> socketio.AsyncClient:
    c = socketio.AsyncClient()
    await c.connect(URL, auth={"token": token}, transports=["websocket"])
    return c


async def main() -> None:
    uid_a, token_a = await make_user("甲")
    uid_b, token_b = await make_user("乙")

    a, b = await client(token_a), await client(token_b)
    state_a = asyncio.Future()
    state_b = asyncio.Future()
    a.on("wall:state", lambda p: state_a.done() or state_a.set_result(p))
    b.on("wall:state", lambda p: state_b.done() or state_b.set_result(p))

    got_created_b = asyncio.Future()
    got_created_a = asyncio.Future()
    b.on("comment:created", lambda c: got_created_b.done() or got_created_b.set_result(c))
    a.on("comment:created", lambda c: got_created_a.done() or got_created_a.set_result(c))

    # 等待初始快照（connect 后立即下发，可能已错过，用 wall:state 主动请求不可行；
    # 直接新建连接来捕获快照）
    await asyncio.sleep(0.3)
    print("[ok] 双客户端握手成功")

    ack = await a.call("comment:create", {"content": "协作很顺畅，建议很好", "x": 800, "y": 400}, timeout=5)
    assert ack["ok"], ack
    cid = ack["data"]["id"]
    print(f"[ok] A 发布贴纸 {cid}, mood={ack['data']['mood']}")

    received = await asyncio.wait_for(got_created_b, timeout=5)
    assert received["id"] == cid and received["x"] == 800
    print("[ok] B 实时收到 A 的新增贴纸（SC-06-1 / SC-12-1）")

    # B 点赞 A 的贴纸
    like_ack = await b.call("comment:like", {"id": cid, "liked": True}, timeout=5)
    assert like_ack["ok"], like_ack
    await asyncio.sleep(0.2)
    print("[ok] B 点赞成功")

    # A 尝试修改 B 的贴纸 -> 用 B 建一张，A 改
    ack_b = await b.call("comment:create", {"content": "B 的卡片", "x": 100, "y": 100}, timeout=5)
    cid_b = ack_b["data"]["id"]
    bad = await a.call("comment:update", {"id": cid_b, "content": "篡改"}, timeout=5)
    assert not bad["ok"] and bad["error"] == "只能编辑自己的卡片", bad
    print("[ok] A 修改 B 的贴纸被拒绝（SC-07-2 / SC-11-1）")

    # 新连接拉取全量快照
    c = await client(token_a)
    snap_future = asyncio.Future()
    c.on("wall:state", lambda p: snap_future.done() or snap_future.set_result(p))
    await c.disconnect()
    c2 = socketio.AsyncClient()
    c2.on("wall:state", lambda p: snap_future.done() or snap_future.set_result(p))
    await c2.connect(URL, auth={"token": token_a}, transports=["websocket"])
    snap = await asyncio.wait_for(snap_future, timeout=5)
    ids = {x["id"] for x in snap["comments"]}
    assert cid in ids and cid_b in ids, ids
    assert len(snap["onlineUsers"]) >= 2
    print(f"[ok] 新连接快照包含 {len(ids)} 张贴纸、{len(snap['onlineUsers'])} 名在线用户（SC-13-1 / SC-04）")

    await a.disconnect()
    await b.disconnect()
    await c2.disconnect()
    print("\nALL E2E CHECKS PASSED")


if __name__ == "__main__":
    asyncio.run(main())
