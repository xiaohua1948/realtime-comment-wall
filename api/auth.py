import hashlib
import secrets
import time
import uuid

import bcrypt
from fastapi import APIRouter, Header, HTTPException, status
from sqlalchemy import select

from api.database import AsyncSessionLocal
from api.models import Session, User
from api.schemas import LoginIn, RegisterIn, TokenOut, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])

SESSION_TTL_SECONDS = 7 * 24 * 3600


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def _color_for(user_id: str) -> str:
    digest = hashlib.md5(user_id.encode("utf-8")).hexdigest()
    hue = int(digest[:4], 16) % 360
    return f"hsl({hue} 65% 55%)"


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        nickname=user.nickname,
        color=user.color,
    )


async def _issue_session(user_id: str) -> str:
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    async with AsyncSessionLocal() as db:
        db.add(
            Session(
                token=token,
                user_id=user_id,
                created_at=now,
                expires_at=now + SESSION_TTL_SECONDS,
            )
        )
        await db.commit()
    return token


async def resolve_token(token: str) -> User | None:
    """校验 session token，返回对应用户；失效返回 None。"""
    now = int(time.time())
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(User)
            .join(Session, Session.user_id == User.id)
            .where(Session.token == token, Session.expires_at > now)
        )
        return result.scalar_one_or_none()


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterIn) -> TokenOut:
    async with AsyncSessionLocal() as db:
        exists = await db.execute(select(User.id).where(User.username == payload.username))
        if exists.scalar_one_or_none() is not None:
            raise HTTPException(status_code=409, detail="用户名已被占用")

        user_id = uuid.uuid4().hex
        user = User(
            id=user_id,
            username=payload.username,
            password_hash=hash_password(payload.password),
            nickname=payload.nickname or payload.username,
            color=_color_for(user_id),
            created_at=int(time.time()),
        )
        db.add(user)
        await db.commit()

    token = await _issue_session(user_id)
    return TokenOut(user=_user_out(user), token=token)


@router.post("/login", response_model=TokenOut)
async def login(payload: LoginIn) -> TokenOut:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.username == payload.username))
        user = result.scalar_one_or_none()

    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="账号或密码错误")

    token = await _issue_session(user.id)
    return TokenOut(user=_user_out(user), token=token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(authorization: str | None = Header(default=None)) -> None:
    token = _bearer_token(authorization)
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Session).where(Session.token == token))
        session = result.scalar_one_or_none()
        if session is not None:
            await db.delete(session)
            await db.commit()


@router.get("/me", response_model=UserOut)
async def me(authorization: str | None = Header(default=None)) -> UserOut:
    user = await resolve_token(_bearer_token(authorization))
    if user is None:
        raise HTTPException(status_code=401, detail="无效的登录状态")
    return _user_out(user)


def _bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="缺少有效的 Authorization 头")
    return authorization.removeprefix("Bearer ").strip()
