import uuid

from fastapi.testclient import TestClient

from api.auth import resolve_token
from api.main import app


def _username() -> str:
    return "u_" + uuid.uuid4().hex[:12]


def test_register_login_me_logout_flow() -> None:
    with TestClient(app) as client:
        username = _username()

        registered = client.post(
            "/api/auth/register",
            json={"username": username, "password": "secret123", "nickname": "测试用户"},
        )
        assert registered.status_code == 201
        body = registered.json()
        assert body["user"]["username"] == username
        assert body["user"]["nickname"] == "测试用户"
        token = body["token"]

        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["id"] == body["user"]["id"]

        logged_in = client.post(
            "/api/auth/login", json={"username": username, "password": "secret123"}
        )
        assert logged_in.status_code == 200
        assert logged_in.json()["user"]["id"] == body["user"]["id"]

        logout = client.post(
            "/api/auth/logout", headers={"Authorization": f"Bearer {token}"}
        )
        assert logout.status_code == 204

        expired = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert expired.status_code == 401


def test_duplicate_username_is_rejected() -> None:
    with TestClient(app) as client:
        username = _username()
        payload = {"username": username, "password": "secret123"}

        assert client.post("/api/auth/register", json=payload).status_code == 201
        response = client.post("/api/auth/register", json=payload)
        assert response.status_code == 409
        assert response.json()["detail"] == "用户名已被占用"


def test_login_with_wrong_password_is_rejected() -> None:
    with TestClient(app) as client:
        username = _username()
        client.post(
            "/api/auth/register", json={"username": username, "password": "secret123"}
        )

        response = client.post(
            "/api/auth/login", json={"username": username, "password": "wrongpass"}
        )
        assert response.status_code == 401
        assert response.json()["detail"] == "账号或密码错误"


def test_validation_rejects_short_fields() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/register", json={"username": "ab", "password": "123"}
        )
        assert response.status_code == 422


def test_resolve_token_rejects_invalid_token() -> None:
    import asyncio

    assert asyncio.run(resolve_token("not-a-real-token")) is None
