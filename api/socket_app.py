import socketio
from socketio.exceptions import ConnectionRefusedError

from api.auth import resolve_token

sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins="*")

# 阶段 1：仅维护连接与用户身份的映射；在线列表广播在阶段 3 实现。
sid_to_user: dict[str, str] = {}


@sio.event
async def connect(sid: str, environ: dict, auth: dict | None = None) -> None:
    token = (auth or {}).get("token")
    user = await resolve_token(token) if token else None
    if user is None:
        raise ConnectionRefusedError("unauthorized")

    sid_to_user[sid] = user.id
    print(f"[socket] connected: {sid} -> {user.username}")


@sio.event
async def disconnect(sid: str) -> None:
    sid_to_user.pop(sid, None)
    print(f"[socket] disconnected: {sid}")
