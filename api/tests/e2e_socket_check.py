"""端到端冒烟：真实 Socket.IO 双客户端验证阶段 2/3/4/6 事件同步、重连、智能整理与个人资料。

运行：PYTHONPATH=. python api/tests/e2e_socket_check.py（需后端已在 8000 启动）
"""

import asyncio
import secrets
import time
import urllib.request
import uuid

import socketio
from sqlalchemy import select, text

from api.auth import hash_password
from api.database import AsyncSessionLocal
from api.models import Session, User

URL = "http://127.0.0.1:8000"


async def make_user(name: str) -> tuple[str, str]:
    uid = uuid.uuid4().hex
    token = secrets.token_urlsafe(24)
    async with AsyncSessionLocal() as db:
        # 分两次 commit 保证 FK 顺序：PostgreSQL 下同一事务内 flush 顺序不保证
        # User 先于 Session，SQLite 因插入顺序恰好正确而未暴露此问题。
        db.add(User(
            id=uid, username=f"{name}_{uid[:6]}", email=f"{uid[:6]}@example.com",
            password_hash=hash_password("secret123"), nickname=name,
            color="hsl(210 65% 55%)", created_at=int(time.time()),
        ))
        await db.commit()
        db.add(Session(token=token, user_id=uid, created_at=int(time.time()),
                       expires_at=int(time.time()) + 3600))
        await db.commit()
    return uid, token


async def client(token: str) -> socketio.AsyncClient:
    c = socketio.AsyncClient()
    await c.connect(URL, auth={"token": token}, transports=["websocket"])
    return c


async def snapshot_of(token: str) -> dict:
    """新建连接拉取一次全量快照后断开。"""
    future: asyncio.Future = asyncio.Future()
    c = socketio.AsyncClient()
    c.on("wall:state", lambda p: future.done() or future.set_result(p))
    await c.connect(URL, auth={"token": token}, transports=["websocket"])
    snap = await asyncio.wait_for(future, timeout=5)
    await c.disconnect()
    return snap


async def main() -> None:
    uid_a, token_a = await make_user("甲")
    uid_b, token_b = await make_user("乙")

    a, b = await client(token_a), await client(token_b)

    # 注册事件监听（必须在触发前完成）
    got_created_b = asyncio.Future()
    got_reorganized_b = asyncio.Future()
    got_profile_b = asyncio.Future()
    b.on("comment:created", lambda c: got_created_b.done() or got_created_b.set_result(c))
    b.on("wall:reorganized", lambda p: got_reorganized_b.done() or got_reorganized_b.set_result(p))
    b.on("user:profile-updated", lambda p: got_profile_b.done() or got_profile_b.set_result(p))

    print("[ok] 双客户端握手成功")

    ack = await a.call("comment:create", {"content": "协作很顺畅，建议很好", "x": 800, "y": 400}, timeout=5)
    assert ack["ok"], ack
    cid = ack["data"]["id"]
    print(f"[ok] A 发布贴纸 {cid}, mood={ack['data']['mood']}")

    received = await asyncio.wait_for(got_created_b, timeout=5)
    assert received["id"] == cid and received["x"] == 800
    print("[ok] B 实时收到 A 的新增贴纸（SC-06-1 / SC-12-1）")

    like_ack = await b.call("comment:like", {"id": cid, "liked": True}, timeout=5)
    assert like_ack["ok"], like_ack
    print("[ok] B 点赞成功")

    ack_b = await b.call("comment:create", {"content": "B 的卡片，有点卡顿", "x": 100, "y": 100}, timeout=5)
    cid_b = ack_b["data"]["id"]
    bad = await a.call("comment:update", {"id": cid_b, "content": "篡改"}, timeout=5)
    assert not bad["ok"] and bad["error"] == "只能编辑自己的卡片", bad
    print("[ok] A 修改 B 的贴纸被拒绝（SC-07-2 / SC-11-1）")

    snap = await snapshot_of(token_a)
    ids = {x["id"] for x in snap["comments"]}
    assert cid in ids and cid_b in ids, ids
    assert len(snap["onlineUsers"]) >= 2
    print(f"[ok] 新连接快照含 {len(ids)} 张贴纸、{len(snap['onlineUsers'])} 名在线用户（SC-13-1 / SC-04）")

    # SC-14-1：断线重连后拉取快照，数量与断开前一致、无重复
    before = {x["id"] for x in (await snapshot_of(token_a))["comments"]}
    await a.disconnect()
    await asyncio.sleep(0.3)
    reconnected = socketio.AsyncClient()
    reconnect_future: asyncio.Future = asyncio.Future()
    reconnected.on("wall:state", lambda p: reconnect_future.done() or reconnect_future.set_result(p))
    await reconnected.connect(URL, auth={"token": token_a}, transports=["websocket"])
    after = await asyncio.wait_for(reconnect_future, timeout=5)
    after_ids = [x["id"] for x in after["comments"]]
    assert set(after_ids) == before, (before, set(after_ids))
    assert len(after_ids) == len(set(after_ids)), "快照不应有重复贴纸"
    print(f"[ok] 断线重连后快照 {len(after_ids)} 张，与断开前一致且无重复（SC-14-1）")

    # SC-17-1：任意在线用户触发智能整理，服务端按情绪聚类并广播统一坐标
    org_ack = await reconnected.call("organize:auto", timeout=5)
    assert org_ack["ok"], org_ack
    reorg = await asyncio.wait_for(got_reorganized_b, timeout=5)
    moved = {m["id"]: (m["x"], m["y"]) for m in reorg["comments"]}
    assert cid in moved and cid_b in moved, moved
    # 正负情绪应被分到不同列（x 坐标不同）
    assert moved[cid][0] != moved[cid_b][0], f"正负情绪应分列: {moved}"
    print(f"[ok] 智能整理广播 {len(moved)} 张新坐标，正负情绪分列（SC-17-1 / SC-17-2）")

    # 整理后仍可编辑拖动（SC-17-2）
    drag_ack = await b.call("comment:move", {"id": cid_b, "x": 333, "y": 444}, timeout=5)
    assert drag_ack["ok"], drag_ack
    print("[ok] 整理后贴纸仍可拖动（SC-17-2）")

    # SC-20-3：A 通过 HTTP 修改昵称/签名，B 实时收到 user:profile-updated
    def http_put_profile():
        import json
        req = urllib.request.Request(
            URL + "/api/auth/profile",
            data=json.dumps({"nickname": "甲改了名", "bio": "来自 e2e"}).encode(),
            headers={"Authorization": f"Bearer {token_a}", "Content-Type": "application/json"},
            method="PUT",
        )
        return urllib.request.urlopen(req, timeout=5).read()

    await asyncio.to_thread(http_put_profile)
    prof = await asyncio.wait_for(got_profile_b, timeout=5)
    assert prof["user"]["nickname"] == "甲改了名", prof
    assert prof["user"]["bio"] == "来自 e2e", prof
    print("[ok] A 修改昵称/签名，B 实时收到 user:profile-updated（SC-20-3）")

    # SC-20-4：新连接快照的 users 表含作者资料（含离线作者）
    snap2 = await snapshot_of(token_b)
    users_map = snap2.get("users", {})
    assert uid_a in users_map, users_map.keys()
    print(f"[ok] 快照 users 表含 {len(users_map)} 名作者资料（SC-20-4）")

    await reconnected.disconnect()
    await b.disconnect()

    # 清理本次 e2e 产生的真实数据，避免污染数据库（SQLite/PG 通用）
    async with AsyncSessionLocal() as db:
        await db.execute(
            text(
                "DELETE FROM likes WHERE user_id IN ("
                "SELECT id FROM users WHERE username LIKE '甲\\_%' ESCAPE '\\' "
                "OR username LIKE '乙\\_%' ESCAPE '\\')"
            )
        )
        await db.execute(
            text(
                "DELETE FROM comments WHERE author_id IN ("
                "SELECT id FROM users WHERE username LIKE '甲\\_%' ESCAPE '\\' "
                "OR username LIKE '乙\\_%' ESCAPE '\\')"
            )
        )
        await db.execute(
            text(
                "DELETE FROM sessions WHERE user_id IN ("
                "SELECT id FROM users WHERE username LIKE '甲\\_%' ESCAPE '\\' "
                "OR username LIKE '乙\\_%' ESCAPE '\\')"
            )
        )
        await db.execute(
            text(
                "DELETE FROM users WHERE username LIKE '甲\\_%' ESCAPE '\\' "
                "OR username LIKE '乙\\_%' ESCAPE '\\'"
            )
        )
        await db.commit()
    print("[ok] e2e 测试数据已清理")
    print("\nALL E2E CHECKS PASSED")


if __name__ == "__main__":
    asyncio.run(main())
