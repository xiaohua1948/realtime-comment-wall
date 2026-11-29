import socketio

sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins="*")


@sio.event
async def connect(sid: str, environ: dict, auth: dict | None = None) -> None:
    """阶段 0 仅建立连接；身份校验在阶段 1/3 实现。"""
    print(f"[socket] connected: {sid}")


@sio.event
async def disconnect(sid: str) -> None:
    print(f"[socket] disconnected: {sid}")
