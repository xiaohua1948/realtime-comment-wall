import pytest

from api.comments import (
    VIRTUAL_HEIGHT,
    VIRTUAL_WIDTH,
    clamp_coordinate,
    validate_content,
)
from api.comments import CommentError


def test_clamp_coordinate_keeps_inside_canvas() -> None:
    assert clamp_coordinate(-10, 2000) == (0.0, float(VIRTUAL_HEIGHT))
    assert clamp_coordinate(3000, -50) == (float(VIRTUAL_WIDTH), 0.0)
    assert clamp_coordinate(800, 400) == (800.0, 400.0)


def test_validate_content_rejects_empty() -> None:
    with pytest.raises(CommentError):
        validate_content("   ")


def test_validate_content_rejects_too_long() -> None:
    with pytest.raises(CommentError):
        validate_content("a" * 201)


def test_validate_content_strips_and_accepts() -> None:
    assert validate_content("  你好  ") == "你好"
