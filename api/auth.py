import asyncio
import hashlib
import secrets
import smtplib
import time
import uuid
from email.message import EmailMessage

import bcrypt
from fastapi import APIRouter, Header, HTTPException, status
from sqlalchemy import or_, select

from api import config
from api.database import AsyncSessionLocal
from api.models import EmailCode, Session, User
from api.schemas import LoginIn, RegisterIn, RegisterVerifyIn, TokenOut, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])

SESSION_TTL_SECONDS = 7 * 24 * 3600
CODE_TTL_SECONDS = 5 * 60
RESEND_COOLDOWN_SECONDS = 60
MAX_CODE_ATTEMPTS = 5


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def generate_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_code(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _color_for(user_id: str) -> str:
    digest = hashlib.md5(user_id.encode("utf-8")).hexdigest()
    hue = int(digest[:4], 16) % 360
    return f"hsl({hue} 65% 55%)"


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        nickname=user.nickname,
        color=user.color,
        avatarUrl=user.avatar_url,
        bio=user.bio,
    )


def user_profile(user: User) -> dict:
    """在线列表/快照/广播用的用户资料（与前端 User 契约一致，不含 email）。

    用 getattr 兜底字段，兼容旧测试替身与未迁移数据行。
    """
    return {
        "id": user.id,
        "username": user.username,
        "nickname": user.nickname,
        "color": user.color,
        "avatarUrl": getattr(user, "avatar_url", "") or "",
        "bio": getattr(user, "bio", "") or "",
    }


def send_verification_email(email: str, code: str) -> None:
    """同步发送邮件，由调用方放入线程池执行，避免阻塞事件循环。"""
    if not config.SMTP_USER or not config.SMTP_PASSWORD:
        raise RuntimeError("SMTP 账号未配置，请检查 .env")

    message = EmailMessage()
    message["Subject"] = "实时评论墙 - 邮箱验证码"
    message["From"] = f"{config.SMTP_FROM_NAME} <{config.SMTP_USER}>"
    message["To"] = email
    message.set_content(
        f"你的注册验证码是：{code}\n\n"
        f"验证码 5 分钟内有效，请勿转发给他人。\n"
        f"— {config.SMTP_FROM_NAME}"
    )

    with smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as server:
        server.login(config.SMTP_USER, config.SMTP_PASSWORD)
        server.send_message(message)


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


@router.post("/register", status_code=status.HTTP_202_ACCEPTED)
async def register(payload: RegisterIn) -> dict:
    now = int(time.time())
    async with AsyncSessionLocal() as db:
        exists = await db.execute(
            select(User.username, User.email).where(
                or_(User.username == payload.username, User.email == payload.email)
            )
        )
        taken = exists.first()
        if taken is not None:
            if taken.username == payload.username:
                raise HTTPException(status_code=409, detail="用户名已被占用")
            if taken.email == payload.email:
                raise HTTPException(status_code=409, detail="邮箱已被占用")

        result = await db.execute(
            select(EmailCode).where(EmailCode.email == payload.email)
        )
        record = result.scalar_one_or_none()
        if record is not None and now - record.sent_at < RESEND_COOLDOWN_SECONDS:
            raise HTTPException(status_code=429, detail="验证码发送过于频繁，请稍后再试")

        code = generate_code()
        if record is None:
            db.add(
                EmailCode(
                    email=payload.email,
                    username=payload.username,
                    nickname=payload.nickname or payload.username,
                    password_hash=hash_password(payload.password),
                    code_hash=hash_code(code),
                    expires_at=now + CODE_TTL_SECONDS,
                    attempts=0,
                    sent_at=now,
                )
            )
        else:
            record.username = payload.username
            record.nickname = payload.nickname or payload.username
            record.password_hash = hash_password(payload.password)
            record.code_hash = hash_code(code)
            record.expires_at = now + CODE_TTL_SECONDS
            record.attempts = 0
            record.sent_at = now

        try:
            await asyncio.to_thread(send_verification_email, payload.email, code)
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"验证码邮件发送失败：{exc}") from exc

        await db.commit()

    return {"detail": "验证码已发送到邮箱，请查收"}


@router.post(
    "/register/verify", response_model=TokenOut, status_code=status.HTTP_201_CREATED
)
async def verify_register(payload: RegisterVerifyIn) -> TokenOut:
    now = int(time.time())
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(EmailCode).where(EmailCode.email == payload.email)
        )
        record = result.scalar_one_or_none()
        if record is None:
            raise HTTPException(status_code=400, detail="请先获取验证码")
        if record.expires_at < now:
            raise HTTPException(status_code=400, detail="验证码已过期，请重新获取")
        if record.attempts >= MAX_CODE_ATTEMPTS:
            raise HTTPException(status_code=400, detail="尝试次数过多，请重新获取验证码")
        if record.code_hash != hash_code(payload.code):
            record.attempts += 1
            await db.commit()
            raise HTTPException(status_code=400, detail="验证码错误")

        existing = await db.execute(
            select(User.id).where(
                or_(User.username == record.username, User.email == payload.email)
            )
        )
        if existing.scalar_one_or_none() is not None:
            raise HTTPException(status_code=409, detail="用户名或邮箱已被占用")

        user_id = uuid.uuid4().hex
        user = User(
            id=user_id,
            username=record.username,
            email=payload.email,
            password_hash=record.password_hash,
            nickname=record.nickname,
            color=_color_for(user_id),
            created_at=now,
        )
        db.add(user)
        await db.delete(record)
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
