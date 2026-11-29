import pytest
from fastapi import HTTPException

from api.auth import (
    _bearer_token,
    _color_for,
    generate_code,
    hash_code,
    hash_password,
    verify_password,
)


def test_password_hash_is_salted_and_verifiable() -> None:
    password = "secret123"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrong", hashed) is False


def test_color_for_is_deterministic() -> None:
    assert _color_for("user-a") == _color_for("user-a")
    assert _color_for("user-a").startswith("hsl(")


def test_code_helpers() -> None:
    code = generate_code()

    assert len(code) == 6
    assert code.isdigit()
    assert hash_code(code) == hash_code(code)
    assert hash_code(code) != hash_code("000000" if code != "000000" else "111111")


def test_bearer_token_parsing() -> None:
    assert _bearer_token("Bearer abc.def") == "abc.def"

    with pytest.raises(HTTPException) as exc:
        _bearer_token(None)
    assert exc.value.status_code == 401
