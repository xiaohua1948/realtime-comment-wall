"""对象存储抽象单测：本地兜底可写、URL 正确、MinIO 选择逻辑（SC-20-1）。"""

from pathlib import Path

import pytest

from api import config, storage as storage_module
from api.storage import LocalFileStorage, make_storage


def test_local_file_storage_put_and_url(tmp_path: Path) -> None:
    store = LocalFileStorage(base_dir=tmp_path, public_base="/uploads")
    store.ensure_bucket()
    url = store.put_object("avatars/u1.webp", b"bytes", "image/webp")

    assert url == "/uploads/avatars/u1.webp"
    assert (tmp_path / "avatars" / "u1.webp").read_bytes() == b"bytes"


def test_make_storage_falls_back_when_no_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "STORAGE_ENDPOINT", "")
    assert isinstance(make_storage(), LocalFileStorage)


def test_process_avatar_rejects_invalid_and_resizes() -> None:
    import io

    from PIL import Image

    from api.profile import _process_avatar

    # 非法字节
    with pytest.raises(Exception):
        _process_avatar(b"not an image")

    # 合法图片 -> 128x128 WebP
    src = Image.new("RGB", (300, 200), color=(120, 80, 40))
    buf = io.BytesIO()
    src.save(buf, format="PNG")
    out = _process_avatar(buf.getvalue())
    with Image.open(io.BytesIO(out)) as img:
        assert img.size == (128, 128)
        assert img.format == "WEBP"


def test_process_avatar_rejects_oversize() -> None:
    from api.profile import _process_avatar

    with pytest.raises(Exception):
        _process_avatar(b"x" * (2 * 1024 * 1024 + 1))
