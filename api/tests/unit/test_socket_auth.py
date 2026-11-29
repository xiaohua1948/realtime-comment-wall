import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from socketio.exceptions import ConnectionRefusedError

from api import socket_app


def _fake_user() -> SimpleNamespace:
    return SimpleNamespace(
        id="user-1", username="alice", nickname="爱丽丝", color="hsl(210 65% 55%)"
    )


def test_connect_rejects_invalid_token() -> None:
    async def run() -> None:
        with patch.object(socket_app, "resolve_token", AsyncMock(return_value=None)):
            with pytest.raises(ConnectionRefusedError):
                await socket_app.connect("sid-1", {}, {"token": "bad"})

    asyncio.run(run())
    assert "sid-1" not in socket_app.sid_to_user


def test_connect_accepts_valid_token() -> None:
    async def run() -> None:
        with patch.object(socket_app, "resolve_token", AsyncMock(return_value=_fake_user())), \
             patch.object(socket_app.comments, "get_all_comments", AsyncMock(return_value=[])), \
             patch.object(socket_app.sio, "emit", AsyncMock()):
            await socket_app.connect("sid-2", {}, {"token": "good"})

    asyncio.run(run())
    assert socket_app.sid_to_user["sid-2"]["id"] == "user-1"
    socket_app.sid_to_user.pop("sid-2", None)


def test_presence_dedups_same_user_multiple_tabs() -> None:
    """AC-02：同一用户多标签页登录，在线列表按用户去重为 1 人。"""
    async def run() -> dict:
        socket_app.sid_to_user.clear()
        socket_app.sid_to_user["sid-tab1"] = {"id": "same-user", "nickname": "甲"}
        socket_app.sid_to_user["sid-tab2"] = {"id": "same-user", "nickname": "甲"}
        socket_app.sid_to_user["sid-other"] = {"id": "other-user", "nickname": "乙"}
        with patch.object(socket_app.sio, "emit", AsyncMock()) as emit_mock:
            await socket_app._broadcast_presence()
        socket_app.sid_to_user.clear()
        return emit_mock.call_args.args[1]

    payload = asyncio.run(run())
    users = payload["users"]
    assert len(users) == 2  # same-user 只出现一次 + other-user
    assert len({u["id"] for u in users}) == 2


def test_disconnect_removes_sid() -> None:
    socket_app.sid_to_user["sid-3"] = {"id": "user-3"}
    asyncio.run(socket_app.disconnect("sid-3"))
    assert "sid-3" not in socket_app.sid_to_user
