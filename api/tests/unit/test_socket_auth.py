import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from socketio.exceptions import ConnectionRefusedError

from api import socket_app


def test_connect_rejects_invalid_token() -> None:
    async def run() -> None:
        with patch.object(socket_app, "resolve_token", AsyncMock(return_value=None)):
            with pytest.raises(ConnectionRefusedError):
                await socket_app.connect("sid-1", {}, {"token": "bad"})

    asyncio.run(run())
    assert "sid-1" not in socket_app.sid_to_user


def test_connect_accepts_valid_token() -> None:
    user = SimpleNamespace(id="user-1", username="alice")

    async def run() -> None:
        with patch.object(socket_app, "resolve_token", AsyncMock(return_value=user)):
            await socket_app.connect("sid-2", {}, {"token": "good"})

    asyncio.run(run())
    assert socket_app.sid_to_user["sid-2"] == "user-1"
    socket_app.sid_to_user.pop("sid-2", None)
