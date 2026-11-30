"""个人资料完善接口（SC-20-1、SC-20-2、SC-20-3、SC-20-5）。

身份一律从 token 解析，忽略请求中的 userId；变更后广播 user:profile-updated。
头像用 Pillow 校验并统一裁切为 128x128 WebP 后交给 ObjectStorage 存储。
"""

from __future__ import annotations

import io

from fastapi import APIRouter, File, Header, HTTPException, UploadFile, status
from pydantic import BaseModel
from PIL import Image, UnidentifiedImageError
from sqlalchemy import select

from api.auth import _bearer_token, _user_out, resolve_token
from api.database import AsyncSessionLocal
from api.models import User
from api.schemas import ProfileIn, UserOut


class ProfileResponse(BaseModel):
    """资料接口统一响应包：{ user: User }（与 spec/02 契约一致）。"""

    user: UserOut
from api.socket_app import broadcast_profile_updated
from api.storage import put_object_async

router = APIRouter(prefix="/api/auth", tags=["profile"])

MAX_AVATAR_BYTES = 2 * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
AVATAR_SIZE = (128, 128)


async def _current_user(authorization: str | None) -> User:
    user = await resolve_token(_bearer_token(authorization))
    if user is None:
        raise HTTPException(status_code=401, detail="无效的登录状态")
    return user


def _process_avatar(raw: bytes) -> bytes:
    """校验并裁切头像：居中正方形 → 128x128 → WebP(quality 80)。"""
    if len(raw) > MAX_AVATAR_BYTES:
        raise HTTPException(status_code=400, detail="头像不能超过 2MB")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            image.verify()
        with Image.open(io.BytesIO(raw)) as image:
            image = image.convert("RGB")
            w, h = image.size
            side = min(w, h)
            left = (w - side) // 2
            top = (h - side) // 2
            image = image.crop((left, top, left + side, top + side))
            image = image.resize(AVATAR_SIZE, Image.LANCZOS)
            out = io.BytesIO()
            image.save(out, format="WEBP", quality=80)
            return out.getvalue()
    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(status_code=400, detail="不是有效的图片文件")


@router.put("/profile", response_model=ProfileResponse)
async def update_profile(
    payload: ProfileIn,
    authorization: str | None = Header(default=None),
) -> ProfileResponse:
    user = await _current_user(authorization)
    nickname = payload.nickname.strip()
    if not nickname or len(nickname) > 20:
        raise HTTPException(status_code=400, detail="昵称须为 1-20 个字符")
    bio = payload.bio.strip()[:60]

    async with AsyncSessionLocal() as db:
        target = await db.get(User, user.id)
        if target is None:
            raise HTTPException(status_code=401, detail="用户不存在")
        target.nickname = nickname
        target.bio = bio
        await db.commit()
        await db.refresh(target)
        out = _user_out(target)

    await broadcast_profile_updated(out.model_dump(exclude={"email"}))
    return ProfileResponse(user=out)


@router.post("/avatar", response_model=ProfileResponse)
async def upload_avatar(
    file: UploadFile = File(...),
    authorization: str | None = Header(default=None),
) -> ProfileResponse:
    user = await _current_user(authorization)
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="仅支持 JPG/PNG/WebP 图片")

    raw = await file.read(MAX_AVATAR_BYTES + 1)
    processed = _process_avatar(raw)
    key = f"avatars/{user.id}.webp"
    avatar_url = await put_object_async(key, processed, "image/webp")

    async with AsyncSessionLocal() as db:
        target = await db.get(User, user.id)
        if target is None:
            raise HTTPException(status_code=401, detail="用户不存在")
        target.avatar_url = avatar_url
        await db.commit()
        await db.refresh(target)
        out = _user_out(target)

    await broadcast_profile_updated(out.model_dump(exclude={"email"}))
    return ProfileResponse(user=out)
