"""个人资料接口集成测试：PUT profile / POST avatar（SC-20-1/2/3/5）。"""

import io
import uuid
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from PIL import Image

from api.auth import hash_password
from api.database import AsyncSessionLocal
from api.main import app
from api.models import Session, User
import time


def _user() -> tuple[str, str]:
    uid = uuid.uuid4().hex
    token = uuid.uuid4().hex
    async def insert():
        async with AsyncSessionLocal() as db:
            db.add(User(
                id=uid, username=f"p_{uid[:10]}", email=f"{uid[:10]}@e.com",
                password_hash=hash_password("secret123"), nickname="原名",
                color="#fff", avatar_url="", bio="", created_at=int(time.time()),
            ))
            await db.commit()  # 先提交用户，保证 session 外键可见
        async with AsyncSessionLocal() as db:
            db.add(Session(token=token, user_id=uid, created_at=int(time.time()), expires_at=int(time.time()) + 3600))
            await db.commit()
    import asyncio
    asyncio.run(insert())
    return uid, token


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_update_profile_and_broadcast() -> None:
    _, token = _user()
    with TestClient(app) as client, patch(
        "api.profile.broadcast_profile_updated", new_callable=AsyncMock
    ) as broadcast:
        res = client.put(
            "/api/auth/profile",
            json={"nickname": "  新昵称  ", "bio": "新的签名"},
            headers=_headers(token),
        )
        assert res.status_code == 200, res.text
        body = res.json()["user"]  # 契约：{ user: User }
        assert body["nickname"] == "新昵称"  # 去空白
        assert body["bio"] == "新的签名"
        broadcast.assert_awaited_once()
        payload = broadcast.await_args.args[0]
        assert payload["nickname"] == "新昵称"
        assert "email" not in payload


def test_update_profile_validation() -> None:
    _, token = _user()
    with TestClient(app) as client:
        # Pydantic 校验失败返回 422，handler 内去空白校验返回 400，均为拒绝
        assert client.put(
            "/api/auth/profile", json={"nickname": "", "bio": ""}, headers=_headers(token)
        ).status_code in (400, 422)
        assert client.put(
            "/api/auth/profile", json={"nickname": "x" * 21, "bio": ""}, headers=_headers(token)
        ).status_code in (400, 422)
        assert client.put(
            "/api/auth/profile", json={"nickname": "ok", "bio": "x" * 61}, headers=_headers(token)
        ).status_code in (400, 422)


def test_update_profile_requires_auth() -> None:
    with TestClient(app) as client:
        assert client.put(
            "/api/auth/profile", json={"nickname": "x", "bio": ""}
        ).status_code == 401


def test_upload_avatar_local_and_broadcast() -> None:
    uid, token = _user()
    buf = io.BytesIO()
    Image.new("RGB", (100, 100), (10, 20, 30)).save(buf, format="PNG")

    fake_url = f"http://storage.test/avatars/{uid}.webp"
    with TestClient(app) as client, patch(
        "api.profile.broadcast_profile_updated", new_callable=AsyncMock
    ), patch(
        "api.profile.put_object_async", new_callable=AsyncMock, return_value=fake_url
    ) as put_mock:
        res = client.post(
            "/api/auth/avatar",
            files={"file": ("a.png", buf.getvalue(), "image/png")},
            headers=_headers(token),
        )
        assert res.status_code == 200, res.text
        avatar_url = res.json()["user"]["avatarUrl"]
        assert avatar_url == fake_url
        assert uid in avatar_url
        # 验证上传的是 128x128 WebP
        key, data, content_type = put_mock.await_args.args
        assert key == f"avatars/{uid}.webp"
        assert content_type == "image/webp"
        with Image.open(io.BytesIO(data)) as img:
            assert img.size == (128, 128)
            assert img.format == "WEBP"


def test_upload_avatar_rejects_bad_type() -> None:
    _, token = _user()
    with TestClient(app) as client:
        res = client.post(
            "/api/auth/avatar",
            files={"file": ("a.txt", b"text", "text/plain")},
            headers=_headers(token),
        )
        assert res.status_code == 400


def test_upload_avatar_ignores_client_user_id() -> None:
    """SC-20-5：服务端以 token 身份为准，请求体里的 userId 被忽略。"""
    uid, token = _user()
    buf = io.BytesIO()
    Image.new("RGB", (50, 50), (1, 2, 3)).save(buf, format="PNG")
    fake_url = f"http://storage.test/avatars/{uid}.webp"
    with TestClient(app) as client, patch(
        "api.profile.broadcast_profile_updated", new_callable=AsyncMock
    ), patch(
        "api.profile.put_object_async", new_callable=AsyncMock, return_value=fake_url
    ) as put_mock:
        res = client.post(
            "/api/auth/avatar",
            data={"userId": "attacker"},
            files={"file": ("a.png", buf.getvalue(), "image/png")},
            headers=_headers(token),
        )
        assert res.status_code == 200
        assert uid in res.json()["user"]["avatarUrl"]  # 用的是 token 的 uid，非 attacker
        assert put_mock.await_args.args[0] == f"avatars/{uid}.webp"  # key 用 token 的 uid
