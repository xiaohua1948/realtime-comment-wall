"""Socket.IO 事件层：连接鉴权 + 贴纸领域事件转发。

服务端为权威数据源：所有写操作委托 api.comments，校验作者/非自赞，
广播时按接收者单独派生 likedByMe。

ack 采用 python-socketio 5.x 机制：handler 的返回值即 ACK 载荷
（{ok, data?, error?}），客户端 emit(event, payload, callback) 接收。
"""

from __future__ import annotations

import asyncio

import socketio
from pydantic import ValidationError
from socketio.exceptions import ConnectionRefusedError
from sqlalchemy import select

from api import comments, organize
from api.auth import resolve_token, user_profile
from api.database import AsyncSessionLocal
from api.models import Comment, User
from api.schemas import (
    CommentCreateIn,
    CommentLikeIn,
    CommentMoveIn,
    CommentUpdateIn,
)

sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins="*")

# sid -> 用户资料字典（在线列表与广播派生用）
sid_to_user: dict[str, dict] = {}
# sid -> token（运行期失效检测用，SC-03-3）
sid_to_token: dict[str, str] = {}

TOKEN_CHECK_INTERVAL = 10  # 秒，token 有效性巡检周期


async def check_expired_tokens() -> None:
    """巡检所有在线连接的 token，失效则通知客户端并断开连接。"""
    expired_sids = [
        sid for sid, token in list(sid_to_token.items())
        if token and await resolve_token(token) is None
    ]
    for sid in expired_sids:
        await sio.emit("auth:expired", to=sid)
        await sio.disconnect(sid)


async def token_watchdog() -> None:
    """后台守护协程：周期性调用 token 巡检。"""
    while True:
        await asyncio.sleep(TOKEN_CHECK_INTERVAL)
        try:
            await check_expired_tokens()
        except Exception:  # 守护任务不应因单次异常退出
            pass


def _ok(data=None) -> dict:
    result = {"ok": True}
    if data is not None:
        result["data"] = data
    return result


def _fail(error: str) -> dict:
    return {"ok": False, "error": error}


def _parse(model, payload):
    """Pydantic 校验载荷，失败抛 ValueError 供事件层转成 ack.error。"""
    try:
        return model.model_validate(payload or {})
    except ValidationError as exc:
        first = exc.errors()[0]
        raise ValueError(f"参数无效：{first.get('msg', '校验失败')}") from exc


async def _broadcast_presence() -> None:
    """在线用户去重后广播（同一用户多标签页只出现一次）。"""
    seen: dict[str, dict] = {}
    for user in sid_to_user.values():
        seen[user["id"]] = user
    await sio.emit("presence:update", {"users": list(seen.values())})


async def _build_user_profiles() -> dict[str, dict]:
    """所有评论作者 + 在线用户的资料表，供贴纸在作者离线时仍渲染昵称/头像。"""
    ids: set[str] = set()
    async with AsyncSessionLocal() as db:
        authors = await db.execute(select(Comment.author_id).distinct())
        ids.update(row[0] for row in authors)
        if ids:
            users = await db.execute(select(User).where(User.id.in_(ids)))
            profiles = {u.id: user_profile(u) for u in users.scalars().all()}
        else:
            profiles = {}
    # 在线用户即使没有评论也要出现
    for u in sid_to_user.values():
        profiles.setdefault(u["id"], u)
    return profiles


async def broadcast_profile_updated(profile: dict) -> None:
    """资料变更后更新在线缓存并广播给所有客户端。"""
    for sid, cached in list(sid_to_user.items()):
        if cached["id"] == profile["id"]:
            sid_to_user[sid] = profile
    await sio.emit("user:profile-updated", {"user": profile})


async def _load_comment(comment_id: str) -> Comment | None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Comment).where(Comment.id == comment_id))
        return result.scalar_one_or_none()


async def _comment_payload(comment_id: str, viewer_id: str) -> dict:
    """按接收者序列化单条评论（likedByMe 派生）。"""
    comment = await _load_comment(comment_id)
    async with AsyncSessionLocal() as db:
        return await comments.serialize_comment(comment, viewer_id, db)


@sio.event
async def connect(sid: str, environ: dict, auth: dict | None = None) -> None:
    token = (auth or {}).get("token")
    user = await resolve_token(token) if token else None
    if user is None:
        raise ConnectionRefusedError("unauthorized")

    profile = user_profile(user)
    sid_to_user[sid] = profile
    sid_to_token[sid] = token

    # 连接成功后立即下发全量快照（阶段 3 重连同样复用）
    unique_users = {u["id"]: u for u in sid_to_user.values()}.values()
    await sio.emit(
        "wall:state",
        {
            "comments": await comments.get_all_comments(user.id),
            "onlineUsers": list(unique_users),
            "viewerId": user.id,
            "users": await _build_user_profiles(),
        },
        to=sid,
    )
    await _broadcast_presence()
    print(f"[socket] connected: {sid} -> {user.username}", flush=True)


@sio.event
async def disconnect(sid: str) -> None:
    sid_to_user.pop(sid, None)
    sid_to_token.pop(sid, None)
    await _broadcast_presence()
    print(f"[socket] disconnected: {sid}", flush=True)


@sio.on("comment:create")
async def comment_create(sid: str, payload: dict) -> dict:
    user = sid_to_user.get(sid)
    if user is None:
        return _fail("未登录")
    try:
        data = _parse(CommentCreateIn, payload)
        created = await comments.create_comment(user["id"], data.content, data.x, data.y)
    except (ValueError, comments.CommentError) as exc:
        return _fail(str(exc))

    # created 的 likeCount=0、likedByMe=False，可直接广播
    await sio.emit("comment:created", created)
    return _ok(created)


@sio.on("comment:update")
async def comment_update(sid: str, payload: dict) -> dict:
    user = sid_to_user.get(sid)
    if user is None:
        return _fail("未登录")
    try:
        data = _parse(CommentUpdateIn, payload)
        updated = await comments.update_comment(user["id"], data.id, data.content)
    except (ValueError, comments.CommentError) as exc:
        return _fail(str(exc))

    # 按接收者派生 likedByMe（SC-07-1、SC-12-1）
    for target_sid, viewer in sid_to_user.items():
        await sio.emit(
            "comment:updated",
            await _comment_payload(updated["id"], viewer["id"]),
            to=target_sid,
        )
    return _ok(updated)


@sio.on("comment:moving")
async def comment_moving(sid: str, payload: dict) -> None:
    """拖动过程高频广播，不写库、无 ack（SC-08-1）。"""
    user = sid_to_user.get(sid)
    if user is None:
        return
    try:
        data = _parse(CommentMoveIn, payload)
        comment = await _load_comment(data.id)
        # 仅允许作者广播移动过程（SC-08-2）
        if comment is None or comment.author_id != user["id"]:
            return
    except ValueError:
        return
    cx, cy = comments.clamp_coordinate(data.x, data.y)
    await sio.emit(
        "comment:moving", {"id": data.id, "x": cx, "y": cy}, include_self=False
    )


@sio.on("comment:move")
async def comment_move(sid: str, payload: dict) -> dict:
    user = sid_to_user.get(sid)
    if user is None:
        return _fail("未登录")
    try:
        data = _parse(CommentMoveIn, payload)
        moved = await comments.move_comment(user["id"], data.id, data.x, data.y)
    except (ValueError, comments.CommentError) as exc:
        return _fail(str(exc))
    await sio.emit("comment:moved", moved)
    return _ok(moved)


@sio.on("comment:like")
async def comment_like(sid: str, payload: dict) -> dict:
    user = sid_to_user.get(sid)
    if user is None:
        return _fail("未登录")
    try:
        data = _parse(CommentLikeIn, payload)
        result = await comments.like_comment(user["id"], data.id, data.liked)
    except (ValueError, comments.CommentError) as exc:
        return _fail(str(exc))

    # 按接收者派生 likedByMe，不广播单一固定值（SC-09-3）
    for target_sid, viewer in sid_to_user.items():
        await sio.emit(
            "comment:liked",
            await comments.liked_state_for(data.id, viewer["id"]),
            to=target_sid,
        )
    return _ok(result)


@sio.on("organize:auto")
async def organize_auto(sid: str) -> dict:
    """智能整理：服务端按情绪聚类计算坐标并广播统一结果（SC-17-1）。

    整理是临时视图，坐标不落库：所有客户端同步展示，刷新后由 wall:state 恢复原始布局。
    """
    user = sid_to_user.get(sid)
    if user is None:
        return _fail("未登录")
    moved = await organize.compute_organized_layout()
    await sio.emit("wall:reorganized", {"comments": moved})
    return _ok({"count": len(moved)})
