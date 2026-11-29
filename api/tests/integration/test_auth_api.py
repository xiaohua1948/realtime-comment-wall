import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.auth import resolve_token
from api.main import app


def _email() -> str:
    return f"u_{uuid.uuid4().hex[:12]}@example.com"


def _register(client: TestClient, email: str, username: str | None = None):
    return client.post(
        "/api/auth/register",
        json={
            "username": username or email.split("@")[0],
            "email": email,
            "password": "secret123",
        },
    )


def test_email_verification_registration_flow() -> None:
    with TestClient(app) as client, patch(
        "api.auth.send_verification_email"
    ) as send_mock, patch("api.auth.generate_code", return_value="123456"):
        email = _email()

        sent = _register(client, email)
        assert sent.status_code == 202
        send_mock.assert_called_once()

        verified = client.post(
            "/api/auth/register/verify", json={"email": email, "code": "123456"}
        )
        assert verified.status_code == 201
        body = verified.json()
        assert body["user"]["email"] == email
        token = body["token"]

        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["id"] == body["user"]["id"]

        assert asyncio_run(resolve_token(token)) is not None


def asyncio_run(coro):
    import asyncio

    return asyncio.run(coro)


def test_wrong_code_is_rejected() -> None:
    with TestClient(app) as client, patch(
        "api.auth.send_verification_email"
    ), patch("api.auth.generate_code", return_value="654321"):
        email = _email()
        _register(client, email)

        response = client.post(
            "/api/auth/register/verify", json={"email": email, "code": "111111"}
        )
        assert response.status_code == 400
        assert response.json()["detail"] == "验证码错误"


def test_duplicate_email_is_rejected() -> None:
    with TestClient(app) as client, patch(
        "api.auth.send_verification_email"
    ), patch("api.auth.generate_code", return_value="123456"):
        email = _email()
        assert _register(client, email).status_code == 202
        verified = client.post(
            "/api/auth/register/verify", json={"email": email, "code": "123456"}
        )
        assert verified.status_code == 201

        response = _register(client, email, username="another_name")
        assert response.status_code == 409
        assert response.json()["detail"] == "邮箱已被占用"


def test_duplicate_username_is_rejected() -> None:
    with TestClient(app) as client, patch(
        "api.auth.send_verification_email"
    ), patch("api.auth.generate_code", return_value="123456"):
        first_email = _email()
        _register(client, first_email, username="unique_name")
        client.post(
            "/api/auth/register/verify", json={"email": first_email, "code": "123456"}
        )

        # 不同邮箱、相同用户名 -> 用户名占用
        response = _register(client, _email(), username="unique_name")
        assert response.status_code == 409
        assert response.json()["detail"] == "用户名已被占用"


def test_resend_cooldown() -> None:
    with TestClient(app) as client, patch(
        "api.auth.send_verification_email"
    ), patch("api.auth.generate_code", return_value="123456"):
        email = _email()
        assert _register(client, email).status_code == 202
        response = _register(client, email)
        assert response.status_code == 429


def test_invalid_email_rejected() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/register",
            json={"username": "abc", "email": "not-an-email", "password": "secret123"},
        )
        assert response.status_code == 422


def test_login_with_wrong_password_is_rejected() -> None:
    with TestClient(app) as client, patch(
        "api.auth.send_verification_email"
    ), patch("api.auth.generate_code", return_value="123456"):
        email = _email()
        username = email.split("@")[0]
        _register(client, email)
        client.post(
            "/api/auth/register/verify", json={"email": email, "code": "123456"}
        )

        response = client.post(
            "/api/auth/login", json={"username": username, "password": "wrongpass"}
        )
        assert response.status_code == 401
        assert response.json()["detail"] == "账号或密码错误"


def test_resolve_token_rejects_invalid_token() -> None:
    import asyncio

    assert asyncio.run(resolve_token("not-a-real-token")) is None
