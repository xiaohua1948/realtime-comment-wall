"""token 失效巡检单元测试（SC-03-3）。"""

import asyncio
from unittest.mock import AsyncMock, patch

from api import socket_app


def _run(coro):
    return asyncio.run(coro)


def test_expired_token_emits_auth_expired_and_disconnects() -> None:
    socket_app.sid_to_token.clear()
    socket_app.sid_to_token["sid-expired"] = "dead-token"
    socket_app.sid_to_user["sid-expired"] = {"id": "u1"}

    async def run():
        with patch.object(socket_app, "resolve_token", AsyncMock(return_value=None)), \
             patch.object(socket_app.sio, "emit", AsyncMock()) as emit, \
             patch.object(socket_app.sio, "disconnect", AsyncMock()) as disconnect:
            await socket_app.check_expired_tokens()
            emit.assert_awaited_once()
            assert emit.call_args[0][0] == "auth:expired"
            assert emit.call_args[1]["to"] == "sid-expired"
            disconnect.assert_awaited_once_with("sid-expired")

    try:
        _run(run())
    finally:
        socket_app.sid_to_token.clear()
        socket_app.sid_to_user.clear()


def test_valid_token_is_not_disconnected() -> None:
    socket_app.sid_to_token.clear()
    socket_app.sid_to_token["sid-ok"] = "live-token"

    async def run():
        with patch.object(socket_app, "resolve_token", AsyncMock(return_value=object())), \
             patch.object(socket_app.sio, "emit", AsyncMock()) as emit, \
             patch.object(socket_app.sio, "disconnect", AsyncMock()) as disconnect:
            await socket_app.check_expired_tokens()
            emit.assert_not_awaited()
            disconnect.assert_not_awaited()

    try:
        _run(run())
    finally:
        socket_app.sid_to_token.clear()


def test_disconnect_clears_token() -> None:
    socket_app.sid_to_token["sid-x"] = "token-x"
    socket_app.sid_to_user["sid-x"] = {"id": "u1"}

    async def run():
        with patch.object(socket_app.sio, "emit", AsyncMock()):
            await socket_app.disconnect("sid-x")

    _run(run())
    assert "sid-x" not in socket_app.sid_to_token
    assert "sid-x" not in socket_app.sid_to_user
