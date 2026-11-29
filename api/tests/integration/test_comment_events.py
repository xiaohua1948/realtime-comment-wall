"""贴纸事件集成测试：走真实数据库，mock sio.emit 捕获广播载荷。

python-socketio 5.x 的 ack 通过 handler 返回值传递，测试直接断言返回值。
"""

import asyncio
import time
import uuid
from unittest.mock import AsyncMock, patch

import pytest

from api import comments, socket_app
from api.database import AsyncSessionLocal
from api.models import User


def _run(coro):
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def clean_sids():
    socket_app.sid_to_user.clear()
    yield
    socket_app.sid_to_user.clear()


def _create_user() -> str:
    """创建真实用户行，满足 comments.author_id 外键约束。"""
    uid = uuid.uuid4().hex

    async def insert():
        async with AsyncSessionLocal() as db:
            db.add(User(
                id=uid, username=f"u_{uid[:12]}", email=f"{uid[:12]}@example.com",
                password_hash="x", nickname=uid[:8], color="#fff", created_at=int(time.time()),
            ))
            await db.commit()

    _run(insert())
    return uid


def _user(uid: str) -> dict:
    return {"id": uid, "username": uid, "nickname": uid, "color": "#fff"}


def test_create_broadcasts_and_returns_ok() -> None:
    uid = _create_user()
    socket_app.sid_to_user["sid-a"] = _user(uid)

    async def run():
        with patch.object(socket_app.sio, "emit", AsyncMock()) as emit:
            res = await socket_app.comment_create(
                "sid-a", {"content": "协作很顺畅，建议很好", "x": 100, "y": 200}
            )
            assert emit.call_args[0][0] == "comment:created"
            created = emit.call_args[0][1]
            assert created["content"] == "协作很顺畅，建议很好"
            assert created["x"] == 100 and created["y"] == 200
            assert created["mood"] == "positive"
            assert created["authorId"] == uid
            assert res["ok"] is True and res["data"]["id"] == created["id"]

    _run(run())


def test_create_rejects_empty_content() -> None:
    uid = _create_user()
    socket_app.sid_to_user["sid-a"] = _user(uid)

    res = _run(socket_app.comment_create("sid-a", {"content": "  ", "x": 1, "y": 2}))
    assert res["ok"] is False
    assert "内容" in res["error"]


def test_update_rejects_non_author() -> None:
    author, attacker = _create_user(), _create_user()
    created = _run(comments.create_comment(author, "原始内容", 10, 10))
    socket_app.sid_to_user["sid-attacker"] = _user(attacker)

    res = _run(socket_app.comment_update(
        "sid-attacker", {"id": created["id"], "content": "篡改"}
    ))
    assert res["ok"] is False
    assert res["error"] == "只能编辑自己的卡片"

    all_comments = _run(comments.get_all_comments(attacker))
    assert next(c for c in all_comments if c["id"] == created["id"])["content"] == "原始内容"


def test_move_clamps_and_persists() -> None:
    uid = _create_user()
    created = _run(comments.create_comment(uid, "测试", 10, 10))
    socket_app.sid_to_user["sid-a"] = _user(uid)

    res = _run(socket_app.comment_move(
        "sid-a", {"id": created["id"], "x": 9999, "y": -100}
    ))
    assert res["ok"] is True
    assert res["data"]["x"] == 1920.0
    assert res["data"]["y"] == 0.0


def test_move_rejects_non_author() -> None:
    """AC-05：A 无法拖动 B 的贴纸（落库 comment:move 强制作者校验）。"""
    owner, attacker = _create_user(), _create_user()
    created = _run(comments.create_comment(owner, "别人的卡片", 10, 10))
    socket_app.sid_to_user["sid-attacker"] = _user(attacker)

    res = _run(socket_app.comment_move(
        "sid-attacker", {"id": created["id"], "x": 500, "y": 500}
    ))
    assert res["ok"] is False
    assert "只能编辑自己的卡片" in res["error"]

    all_comments = _run(comments.get_all_comments(owner))
    moved = next(c for c in all_comments if c["id"] == created["id"])
    assert moved["x"] == 10 and moved["y"] == 10


def test_like_toggle_and_self_like_rejected() -> None:
    author, liker = _create_user(), _create_user()
    created = _run(comments.create_comment(author, "请点赞", 10, 10))
    cid = created["id"]

    # 作者自赞被拒
    with pytest.raises(comments.CommentError):
        _run(comments.like_comment(author, cid, True))

    # 他人点赞 -> 计数 1
    state = _run(comments.like_comment(liker, cid, True))
    assert state["likeCount"] == 1

    # 按接收者派生 likedByMe
    liker_state = _run(comments.liked_state_for(cid, liker))
    author_state = _run(comments.liked_state_for(cid, author))
    assert liker_state["likedByMe"] is True
    assert author_state["likedByMe"] is False
    assert liker_state["likeCount"] == author_state["likeCount"] == 1

    # 取消点赞 -> 计数 0
    state = _run(comments.like_comment(liker, cid, False))
    assert state["likeCount"] == 0


def test_wall_state_is_per_viewer() -> None:
    author = _create_user()
    created = _run(comments.create_comment(author, "快照测试", 10, 10))
    snapshot = _run(comments.get_all_comments(author))
    target = next(c for c in snapshot if c["id"] == created["id"])
    assert target["likedByMe"] is False
    assert target["likeCount"] == 0
