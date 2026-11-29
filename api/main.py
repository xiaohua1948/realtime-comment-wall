import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

import socketio
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api.auth import router as auth_router
from api.database import init_db
from api.socket_app import sio, token_watchdog

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "web" / "dist"

@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    watchdog = asyncio.create_task(token_watchdog())
    try:
        yield
    finally:
        watchdog.cancel()
        try:
            await watchdog
        except asyncio.CancelledError:
            pass


app = FastAPI(title="实时评论墙", version="0.1.0", lifespan=lifespan)
app.include_router(auth_router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "realtime-comment-wall"}


# Socket.IO 与 FastAPI 共用同一端口：SIO 路径交给 socket.io，其余交给 FastAPI
application = socketio.ASGIApp(sio, app)


# 生产静态资源托管（放在 API 路由之后，避免覆盖 /health 等）
if (DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")


@app.get("/{full_path:path}")
async def spa(full_path: str) -> FileResponse:
    index = DIST / "index.html"
    if not index.exists():
        index = ROOT / "web" / "index.html"
    return FileResponse(index)
